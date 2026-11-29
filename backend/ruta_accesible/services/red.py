from math import cos, hypot, radians
from sqlite3 import Connection

from .enrutamiento import Point, Segment

LOCATIONS = """
SELECT l.report_id,l.lat,l.lng,l.segment_id,l.map_effect,l.reviewed_at,
       r.title,r.type_id,s.name AS segment_name,e.status_id
FROM report_locations l
JOIN reports r ON r.id=l.report_id
JOIN report_events e ON e.id=(SELECT id FROM report_events WHERE report_id=r.id ORDER BY id DESC LIMIT 1)
LEFT JOIN map_segments s ON s.id=l.segment_id
"""


def active_barriers(db: Connection) -> list[dict]:
    return [dict(row) for row in db.execute(
        LOCATIONS + " WHERE l.map_effect != 'hidden' AND e.status_id != 'resolved' ORDER BY r.id DESC"
    )]


def segments(db: Connection, barriers: list[dict] | None = None) -> list[Segment]:
    barriers_by_segment: dict[int, list[str]] = {}
    for barrier in barriers if barriers is not None else active_barriers(db):
        if barrier["segment_id"] is not None:
            barriers_by_segment.setdefault(barrier["segment_id"], []).append(barrier["map_effect"])

    result = []
    rows = db.execute("""
        SELECT s.*, a.lat AS alat,a.lng AS alng,b.lat AS blat,b.lng AS blng,
               c.stairs,c.crossing,c.surface,c.slope_percent,c.width_cm,c.notes,c.checked_at,c.verified
        FROM map_segments s
        JOIN map_junctions a ON a.id=s.start_id JOIN map_junctions b ON b.id=s.end_id
        LEFT JOIN segment_checks c ON c.id=(SELECT id FROM segment_checks WHERE segment_id=s.id ORDER BY id DESC LIMIT 1)
        ORDER BY s.id
    """)
    for row in rows:
        effects = barriers_by_segment.get(row["id"], [])
        quality = "demo" if row["is_demo"] else "verified" if row["verified"] else "unknown"
        result.append(Segment(
            row["id"], row["name"], row["start_id"], row["end_id"], (row["alat"], row["alng"]),
            (row["blat"], row["blng"]), quality, None if row["stairs"] is None else bool(row["stairs"]),
            row["crossing"] or "unknown", row["surface"] or "unknown", row["slope_percent"], row["width_cm"],
            row["notes"] or "", None if quality == "demo" else row["checked_at"], "closed" in effects, len(effects),
        ))
    return result


def junctions(db: Connection) -> list[dict]:
    return [dict(row) for row in db.execute("SELECT id,name,lat,lng FROM map_junctions ORDER BY id")]


def near_segment(db: Connection, point: Point) -> int | None:
    """Relaciona un aviso con el tramo más cercano cuando está a 35 m o menos."""
    scale = cos(radians(point[0]))

    def xy(other):
        return ((other[1] - point[1]) * 111195 * scale, (other[0] - point[0]) * 111195)

    def gap(segment):
        ax, ay = xy(segment.a)
        bx, by = xy(segment.b)
        dx, dy = bx - ax, by - ay
        length_squared = dx**2 + dy**2
        t = max(0, min(1, -(ax * dx + ay * dy) / length_squared)) if length_squared else 0
        return hypot(ax + t * dx, ay + t * dy)

    closest = min(((gap(segment), segment.id) for segment in segments(db, [])), default=None)
    return closest[1] if closest and closest[0] <= 35 else None


def attach_report(db: Connection, report_id: int, lat: float, lng: float) -> None:
    db.execute(
        "INSERT INTO report_locations(report_id,segment_id,lat,lng) VALUES (?,?,?,?)",
        (report_id, near_segment(db, (lat, lng)), lat, lng),
    )
