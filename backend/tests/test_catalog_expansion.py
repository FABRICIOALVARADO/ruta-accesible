import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from backend.ruta_accesible.catalogs import DEMO_PLACES, PUBLIC_PLACES
from backend.ruta_accesible.config import Settings
from backend.ruta_accesible.database import connect, initialize, seed_public_places


class CatalogExpansionTest(unittest.TestCase):
    def test_restart_preserves_edited_archived_and_deleted_places(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Settings(motor="sqlite", database=Path(directory) / "test.db", legacy_database=None)
            initialize(settings)
            with closing(connect(settings.database)) as db, db:
                self.assertEqual(db.execute("SELECT count(*) FROM places").fetchone()[0], len(DEMO_PLACES) + len(PUBLIC_PLACES))
                new = db.execute("SELECT * FROM places WHERE name=?", (PUBLIC_PLACES[0][0],)).fetchone()
                self.assertFalse(new["is_demo"])
                self.assertIsNone(new["verified_at"])
                self.assertEqual(db.execute("SELECT count(*) FROM place_facilities WHERE place_id=?", (new["id"],)).fetchone()[0], 0)
                db.execute("UPDATE places SET description='Descripción revisada por el administrador', archived_at='2026-11-30' WHERE id=?", (new["id"],))
                db.execute("DELETE FROM places WHERE name=?", (PUBLIC_PLACES[1][0],))
            initialize(settings)
            with closing(connect(settings.database)) as db:
                self.assertEqual(db.execute("SELECT count(*) FROM places").fetchone()[0], len(DEMO_PLACES) + len(PUBLIC_PLACES) - 1)
                item = db.execute("SELECT * FROM places WHERE id=?", (new["id"],)).fetchone()
                self.assertEqual(item["description"], "Descripción revisada por el administrador")
                self.assertEqual(item["archived_at"], "2026-11-30")

    def test_expansion_respects_matching_existing_place(self):
        with tempfile.TemporaryDirectory() as directory:
            settings = Settings(motor="sqlite", database=Path(directory) / "test.db", legacy_database=None)
            initialize(settings)
            with closing(connect(settings.database)) as db, db:
                db.execute("DELETE FROM metadata WHERE [key]='public-places-2026-11'")
                db.execute("UPDATE places SET name='CATEDRAL DE HUANCAYO', description='Ficha local conservada sin cambios' WHERE name=?", (PUBLIC_PLACES[0][0],))
                seed_public_places(db)
                self.assertEqual(db.execute("SELECT count(*) FROM places").fetchone()[0], len(DEMO_PLACES) + len(PUBLIC_PLACES))
                self.assertEqual(db.execute("SELECT description FROM places WHERE name='CATEDRAL DE HUANCAYO'").fetchone()[0], "Ficha local conservada sin cambios")
