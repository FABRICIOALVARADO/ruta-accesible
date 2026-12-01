import unittest
from unittest.mock import patch

from backend.ruta_accesible.config import Settings, parse_odbc
from backend.ruta_accesible.repositories.conexion import cadena_sql


class ConfigurationTest(unittest.TestCase):
    def settings(self, **env):
        with patch("backend.ruta_accesible.config.read_env", return_value=env):
            return Settings.from_env()

    def test_db_aliases_and_windows_authentication(self):
        settings = self.settings(DB_SERVER="servidor", DB_PORT="1435", DB_NAME="Ruta_Test",
                                 DB_USER="ignorado", DB_TRUSTED="1", DB_DRIVER="ODBC Driver 17 for SQL Server",
                                 DB_ENCRYPT="no", DB_TRUST_CERT="no")
        values = parse_odbc(cadena_sql(settings))
        self.assertEqual(values["SERVER"], "servidor,1435")
        self.assertEqual(values["DATABASE"], "Ruta_Test")
        self.assertEqual(values["DRIVER"], "ODBC Driver 17 for SQL Server")
        self.assertEqual(values["ENCRYPT"], "no")
        self.assertEqual(values["TRUSTSERVERCERTIFICATE"], "no")
        self.assertEqual(values["TRUSTED_CONNECTION"], "yes")
        self.assertNotIn("UID", values)

    def test_sqlserver_options_win_over_db_aliases(self):
        settings = self.settings(SQLSERVER_SERVIDOR=r"localhost\SQLEXPRESS", DB_SERVER="viejo",
                                 DB_PORT="1435", SQLSERVER_BASE="Actual", DB_NAME="Anterior",
                                 SQLSERVER_USUARIO="", DB_USER="sa", DB_TRUSTED="0",
                                 SQLSERVER_CONFIAR_CERTIFICADO="1", DB_TRUST_CERT="no")
        values = parse_odbc(cadena_sql(settings))
        self.assertEqual(values["SERVER"], r"localhost\SQLEXPRESS")
        self.assertEqual(values["DATABASE"], "Actual")
        self.assertEqual(values["TRUSTED_CONNECTION"], "yes")
        self.assertEqual(values["TRUSTSERVERCERTIFICATE"], "yes")

    def test_sql_credentials_are_escaped_and_not_printed(self):
        password = "secret};DATABASE=otra;{x"
        settings = self.settings(DB_USER="usuario", DB_PASSWORD=password)
        values = parse_odbc(cadena_sql(settings))
        self.assertEqual(values["PWD"], password)
        self.assertEqual(values["DATABASE"], "RutaAccesible")
        self.assertNotIn(password, repr(settings))
        self.assertNotIn("usuario", repr(settings).split("usuario_sql")[0])

    def test_custom_string_database_and_master_override(self):
        custom = "DRIVER={ODBC Driver 18 for SQL Server};SERVER=equipo;Initial Catalog=Personal;UID=app;PWD={a;b}}c}"
        settings = self.settings(SQLSERVER_CONNECTION_STRING=custom)
        self.assertEqual(settings.base_sql, "Personal")
        self.assertEqual(parse_odbc(cadena_sql(settings))["DATABASE"], "Personal")
        master = parse_odbc(cadena_sql(settings, "master"))
        self.assertEqual(master["DATABASE"], "master")
        self.assertEqual(master["PWD"], "a;b}c")
        self.assertNotIn("INITIAL CATALOG", master)
        self.assertNotIn(custom, repr(settings))

        isolated = self.settings(SQLSERVER_CONNECTION_STRING=custom, SQLSERVER_BASE="Ruta_Test")
        self.assertEqual(isolated.base_sql, "Ruta_Test")
        self.assertEqual(parse_odbc(cadena_sql(isolated))["DATABASE"], "Ruta_Test")
        self.assertEqual(parse_odbc(cadena_sql(isolated, "master"))["DATABASE"], "master")

    def test_custom_string_without_database_uses_configured_name(self):
        settings = self.settings(SQLSERVER_CONNECTION_STRING="DSN=RutaLocal;Trusted_Connection=yes", DB_NAME="MiRuta")
        self.assertEqual(parse_odbc(cadena_sql(settings))["DATABASE"], "MiRuta")

    def test_rejects_ambiguous_or_malformed_custom_strings_without_exposing_secrets(self):
        for custom in ("DATABASE=one;Initial Catalog=two", "PWD={secret", "PWD={secret}junk", "secret"):
            with self.subTest(custom=custom), self.assertRaises(ValueError) as raised:
                self.settings(SQLSERVER_CONNECTION_STRING=custom)
            self.assertNotIn("secret", str(raised.exception))


if __name__ == "__main__":
    unittest.main()
