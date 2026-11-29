from dataclasses import asdict
from ..repositories.conexion import ErroresIntegridad, ahora_utc, bloquear_escritura, guardar_unico, insertar_id

from fastapi import APIRouter, HTTPException

from ..dependencies import Admin, Database, Member
from ..schemas.mapa import (
    CheckInput, CompareInput, EntranceInput, JunctionInput, MapEffectInput,
    PreferenceInput, SegmentInput, WalkInput,
)
from ..services.enrutamiento import Preferences, compare, metres, nearest_node, route_data, shortest_path

from ..services.red import LOCATIONS, active_barriers, junctions, segments

router = APIRouter(prefix="/map", tags=["Mapa de accesibilidad"])
admin = APIRouter(prefix="/admin/map", tags=["Verificación de campo"])

@router.get("/network")
def network(db: Database):
    barriers = active_barriers(db)
    return {"junctions": junctions(db), "segments": [item.public() for item in segments(db, barriers)], "barriers": barriers}


@router.post("/compare")
def compare_routes(payload: CompareInput, db: Database):
    network_segments = segments(db)
    nodes = {node["id"]: (node["lat"], node["lng"]) for node in junctions(db)}
    # Las pruebas usan su propia red. Si hay una red real conectada, tiene prioridad.
    origin = payload.origin.lat, payload.origin.lng
    destination = payload.destination.lat, payload.destination.lng
    prefs = Preferences(**payload.preferences.model_dump())
    real = [item for item in network_segments if item.quality != "demo"]
    pilot = [item for item in network_segments if item.quality == "demo"]
    response = {"direct": None, "alternative": None, "reason": "outside", "snap": None}
    for subset in (pilot,) if payload.demonstration else (real, pilot):
        connected = {node for item in subset for node in (item.start, item.end)}
        coverage = {node: nodes[node] for node in connected}
        start, end = nearest_node(origin, coverage), nearest_node(destination, coverage)
        if not start or not end:
            continue
        if start[0] == end[0]:
            response = response | {"reason": "same"}
            continue
        options = compare(subset, start[0], end[0], prefs)
        return options | {
            "reason": "ok" if options["direct"] else "disconnected",
            "snap": {"origin_m": round(start[1]), "destination_m": round(end[1])},
        }
    return response


@router.get("/walks")
def walks(db: Database):
    options = segments(db)
    nodes = {row["id"]: row for row in junctions(db)}
    result = []
    for row in db.execute("SELECT * FROM curated_walks ORDER BY is_demo,id"):
        record = dict(row)
        demo = bool(record["is_demo"])
        prefs = Preferences(avoid_rough=True, verified_only=not demo)
        available = [segment for segment in options if (segment.quality == "demo") == demo]
        route = shortest_path(available, record["start_id"], record["end_id"], prefs, accessible=True)
        result.append(record | {
            "origin": nodes[record["start_id"]], "destination": nodes[record["end_id"]],
            "route": route_data(route, prefs) if route else None,
            "state": "demo" if demo else "verified" if route else "unavailable",
        })
    return result


@router.get("/places/{place_id}/access")
def access(place_id: int, db: Database):
    row = db.execute(
        "SELECT a.steps,a.door_cm,a.toilet,a.entrance,a.photo_url,a.notes,a.verified,a.checked_at "
        "FROM place_access a JOIN places p ON p.id=a.place_id WHERE p.id=? AND p.archived_at IS NULL", (place_id,),
    ).fetchone()
    return dict(row) | {"verified": bool(row["verified"])} if row else None


@router.get("/preferences")
def get_preferences(user: Member, db: Database):
    row = db.execute(
        "SELECT avoid_stairs,avoid_rough,verified_only,max_slope,min_width FROM route_preferences WHERE user_id=?",
        (user["id"],),
    ).fetchone()
    return asdict(Preferences()) if row is None else PreferenceInput.model_validate(dict(row)).model_dump()


@router.put("/preferences")
def save_preferences(payload: PreferenceInput, user: Member, db: Database):
    values = payload.model_dump()
    with db:
        guardar_unico(db, "route_preferences", {"user_id": user["id"]}, values)
    return values


@admin.post("/junctions", status_code=201)
def add_junction(payload: JunctionInput, user: Admin, db: Database):
    if not (-12.25 <= payload.lat <= -11.90 and -75.40 <= payload.lng <= -74.99):
        raise HTTPException(422, "Registra puntos en Huancayo y su entorno urbano.")
    try:
        with db:
            campos = {"name": payload.name, "lat": round(payload.lat, 7), "lng": round(payload.lng, 7)}
            identificador = insertar_id(db, "map_junctions", campos)
            record = campos | {"id": identificador}
    except ErroresIntegridad as error:
        raise HTTPException(409, "Ya hay un punto en esas coordenadas.") from error
    return dict(record)


@admin.post("/segments", status_code=201)
def add_segment(payload: SegmentInput, user: Admin, db: Database):
    start, end = sorted((payload.start_id, payload.end_id))
    nodes = db.execute("SELECT lat,lng FROM map_junctions WHERE id IN (?,?) ORDER BY id", (start, end)).fetchall()
    if len(nodes) != 2:
        raise HTTPException(404, "No encontramos ambos puntos.")
    length = metres((nodes[0]["lat"], nodes[0]["lng"]), (nodes[1]["lat"], nodes[1]["lng"]))
    if not 1 <= length <= 1000:
        raise HTTPException(422, "Agrega tramos de entre 1 y 1.000 m.")
    try:
        with db:
            identifier = insertar_id(db, "map_segments", {"name": payload.name, "start_id": start, "end_id": end})
    except ErroresIntegridad as error:
        raise HTTPException(409, "Ya existe un tramo entre esos puntos.") from error
    return {"id": identifier}


@admin.post("/segments/{segment_id}/checks", status_code=201)
def inspect_segment(segment_id: int, payload: CheckInput, user: Admin, db: Database):
    segment = db.execute("SELECT is_demo FROM map_segments WHERE id=?", (segment_id,)).fetchone()
    if segment is None:
        raise HTTPException(404, "El tramo no existe.")
    if segment["is_demo"] and payload.verified:
        raise HTTPException(409, "Crea un tramo real para registrar una revisión de campo.")
    with db:
        insertar_id(db, "segment_checks", payload.model_dump() | {"segment_id": segment_id, "checked_by": user["id"]})
    return {"id": segment_id}


@admin.get("/reports")
def map_reports(user: Admin, db: Database):
    return [dict(row) for row in db.execute(LOCATIONS + " ORDER BY r.id DESC")]


@admin.put("/reports/{report_id}")
def review_barrier(report_id: int, payload: MapEffectInput, user: Admin, db: Database):
    with db:
        bloquear_escritura(db, f"reporte:{report_id}")
        report = db.execute(LOCATIONS + " WHERE r.id=?", (report_id,)).fetchone()
        if report is None:
            raise HTTPException(404, "No encontramos un reporte con ubicación.")
        if payload.effect != "hidden" and report["status_id"] == "resolved":
            raise HTTPException(409, "Reabre el reporte desde Administración para publicar un aviso vigente.")
        if payload.effect == "closed" and report["segment_id"] is None:
            raise HTTPException(409, "El aviso está fuera de los tramos registrados. Puedes mostrarlo como advertencia.")
        if payload.effect != "hidden" and report["status_id"] == "pending":
            db.execute("INSERT INTO report_events(report_id,status_id,actor_id) VALUES (?,'reviewing',?)", (report_id, user["id"]))
        db.execute(
            "UPDATE report_locations SET map_effect=?,reviewed_by=?,reviewed_at=? WHERE report_id=?",
            (payload.effect, user["id"], ahora_utc(), report_id),
        )
    return {"effect": payload.effect}


@admin.put("/places/{place_id}/access")
def review_access(place_id: int, payload: EntranceInput, user: Admin, db: Database):
    place = db.execute("SELECT is_demo FROM places WHERE id=? AND archived_at IS NULL", (place_id,)).fetchone()
    if not place:
        raise HTTPException(404, "El lugar no está disponible.")
    if place["is_demo"] and payload.verified:
        raise HTTPException(409, "Primero publica la ficha como un lugar real en Administración.")
    with db:
        guardar_unico(db, "place_access", {"place_id": place_id},
                      payload.model_dump() | {"checked_by": user["id"], "checked_at": ahora_utc()})
    return {"id": place_id}


@admin.post("/walks", status_code=201)
def publish_walk(payload: WalkInput, user: Admin, db: Database):
    with db:
        bloquear_escritura(db, "publicar-recorrido")
        route = shortest_path(segments(db), payload.start_id, payload.end_id,
                              Preferences(verified_only=True, avoid_rough=True), accessible=True)
        if not route:
            raise HTTPException(409, "Conecta los puntos mediante tramos verificados y sin cierres antes de publicar.")
        try:
            identificador = insertar_id(db, "curated_walks", payload.model_dump())
        except ErroresIntegridad as error:
            raise HTTPException(409, "Ya existe un recorrido con ese nombre.") from error
        return {"id": identificador}
