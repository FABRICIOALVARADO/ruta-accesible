from .conexion import Conexion, SQLServer, ahora_utc, insertar_id

from fastapi import HTTPException

from ..catalogs import CATALOGS
from ..database import assign_facilities, fold
from ..schemas.directorio import PlaceInput

def consulta_lugares(db: Conexion) -> str:
    agregado = "STRING_AGG(facility_id, ',')" if isinstance(db, SQLServer) else "group_concat(facility_id, ',')"
    return f"""
SELECT p.*, c.name AS category, d.name AS district,
       (SELECT {agregado} FROM place_facilities WHERE place_id=p.id) AS facilities,
       (SELECT count(*) FROM reviews WHERE place_id=p.id) AS review_count,
       (SELECT round(avg(CAST(rating AS FLOAT)),1) FROM reviews WHERE place_id=p.id) AS rating
FROM places p
JOIN categories c ON c.id=p.category_id
JOIN districts d ON d.id=p.district_id
"""


def as_place(row) -> dict:
    place = dict(row)
    place["facilities"] = sorted(place["facilities"].split(",")) if place["facilities"] else []
    place["is_demo"] = bool(place["is_demo"])
    return place


def check_catalog(table: str, values: list[str] | set[str]) -> None:
    if any(code not in CATALOGS[table] for code in values):
        raise HTTPException(422, "Selecciona una opción válida del catálogo.")


def get_place(db: Conexion, place_id: int, include_archived: bool = False) -> dict:
    condition = "p.id=?" if include_archived else "p.id=? AND p.archived_at IS NULL"
    row = db.execute(consulta_lugares(db) + f" WHERE {condition}", (place_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "El lugar no está disponible.")
    return as_place(row)


def list_places(db: Conexion, q="", district="", category="", facilities=(), verified=False, include_archived=False):
    conditions, parameters = [], []
    if not include_archived:
        conditions.append("p.archived_at IS NULL")
    if q.strip():
        if isinstance(db, SQLServer):
            conditions.append("CHARINDEX(?, CONCAT(p.name, ' ', p.address, ' ', d.name) COLLATE Latin1_General_100_CI_AI_SC) > 0")
        else:
            conditions.append("instr(fold(p.name || ' ' || p.address || ' ' || d.name), ?) > 0")
        parameters.append(fold(q.strip()))
    if district:
        check_catalog("districts", [district])
        conditions.append("p.district_id=?")
        parameters.append(district)
    if category:
        check_catalog("categories", [category])
        conditions.append("p.category_id=?")
        parameters.append(category)
    if verified:
        conditions.append("p.verified_at IS NOT NULL")
    check_catalog("facilities", set(facilities))
    for facility in set(facilities):
        conditions.append("EXISTS (SELECT 1 FROM place_facilities WHERE place_id=p.id AND facility_id=?)")
        parameters.append(facility)
    where = " WHERE " + " AND ".join(conditions) if conditions else ""
    return [as_place(row) for row in db.execute(consulta_lugares(db) + where + " ORDER BY p.id", parameters)]


def save_place(db: Conexion, payload: PlaceInput, place_id: int | None = None) -> dict:
    check_catalog("districts", [payload.district_id])
    check_catalog("categories", [payload.category_id])
    check_catalog("facilities", payload.facilities)
    campos = payload.model_dump(exclude={"facilities", "verified"})
    fecha = ahora_utc() if payload.verified else None
    with db:
        if place_id is None:
            place_id = insertar_id(db, "places", campos | {"verified_at": fecha})
        else:
            asignaciones = ", ".join(f"[{c}]=?" for c in campos)
            changed = db.execute(
                f"UPDATE places SET {asignaciones}, verified_at=CASE WHEN ?=1 THEN COALESCE(verified_at,?) END WHERE id=?",
                (*campos.values(), int(payload.verified), fecha, place_id),
            ).rowcount
            if not changed:
                raise HTTPException(404, "El lugar no existe.")
            db.execute("DELETE FROM place_facilities WHERE place_id=?", (place_id,))
        assign_facilities(db, place_id, sorted(payload.facilities))
    return get_place(db, place_id, include_archived=True)
