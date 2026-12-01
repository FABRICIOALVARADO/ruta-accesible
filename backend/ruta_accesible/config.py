import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def read_env() -> dict[str, str]:
    """Lee la configuración local. Las variables del sistema tienen prioridad."""
    values: dict[str, str] = {}
    file = ROOT / ".env"
    if file.is_file():
        for raw in file.read_text(encoding="utf-8-sig").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", maxsplit=1)
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
                value = value[1:-1]
            values[key.strip()] = value
    return values | dict(os.environ)


def parse_odbc(connection: str) -> dict[str, str]:
    """Lee atributos ODBC, incluidas contraseñas con ; o llaves escapadas."""
    attributes: dict[str, str] = {}
    position = 0
    while position < len(connection):
        while position < len(connection) and (connection[position].isspace() or connection[position] == ";"):
            position += 1
        if position == len(connection):
            break
        equal = connection.find("=", position)
        if equal < 0 or ";" in connection[position:equal]:
            raise ValueError("SQLSERVER_CONNECTION_STRING contiene un atributo ODBC inválido.")
        key = connection[position:equal].strip().upper()
        if not key or any(character in key for character in "{}"):
            raise ValueError("SQLSERVER_CONNECTION_STRING contiene un atributo ODBC inválido.")
        key = "DATABASE" if key == "INITIAL CATALOG" else key
        position = equal + 1
        while position < len(connection) and connection[position].isspace():
            position += 1
        if position < len(connection) and connection[position] == "{":
            position += 1
            value = []
            while position < len(connection):
                character = connection[position]
                position += 1
                if character == "}":
                    if position < len(connection) and connection[position] == "}":
                        value.append("}")
                        position += 1
                    else:
                        break
                else:
                    value.append(character)
            else:
                raise ValueError("SQLSERVER_CONNECTION_STRING contiene una llave sin cerrar.")
            while position < len(connection) and connection[position].isspace():
                position += 1
            if position < len(connection) and connection[position] != ";":
                raise ValueError("SQLSERVER_CONNECTION_STRING contiene texto después de una llave.")
            parsed = "".join(value)
        else:
            end = connection.find(";", position)
            end = len(connection) if end < 0 else end
            parsed = connection[position:end].strip()
            position = end
        if key in attributes:
            raise ValueError("SQLSERVER_CONNECTION_STRING contiene atributos duplicados.")
        attributes[key] = parsed
    return attributes


def env_bool(value: str) -> bool:
    if value.strip().lower() in {"1", "yes", "true", "on"}:
        return True
    if value.strip().lower() in {"0", "no", "false", "off"}:
        return False
    raise ValueError("Usa 1/0, yes/no o true/false para las opciones de SQL Server.")


@dataclass(frozen=True)
class Settings:
    motor: str = "sqlserver"
    servidor: str = r"localhost\SQLEXPRESS"
    base_sql: str = "RutaAccesible"
    usuario_sql: str = field(default="", repr=False)
    clave_sql: str = field(default="", repr=False)
    confiar_certificado: bool = True
    controlador_sql: str = "ODBC Driver 18 for SQL Server"
    cifrar_sql: bool = True
    autenticacion_windows: bool | None = None
    conexion_sql: str = field(default="", repr=False)
    database: Path = ROOT / "data" / "ruta-accesible-fastapi.db"
    legacy_database: Path | None = ROOT / "data" / "ruta-accesible.db"
    frontend: Path = ROOT / "frontend" / "dist" / "ruta-accesible" / "browser"
    maps_key: str = field(default="", repr=False)
    map_id: str = "DEMO_MAP_ID"
    admin_email: str = field(default="", repr=False)
    admin_password: str = field(default="", repr=False)
    app_origin: str = ""
    secure_cookie: bool = False

    @classmethod
    def from_env(cls) -> "Settings":
        env = read_env()
        legacy = env.get("LEGACY_DATABASE_PATH", "data/ruta-accesible.db")
        motor = env.get("DATABASE_ENGINE", "sqlserver").lower()
        if motor not in ("sqlserver", "sqlite"):
            raise ValueError("DATABASE_ENGINE debe ser sqlserver o sqlite.")
        def option(primary, alias, default=""):
            return env[primary] if primary in env else env.get(alias, default)
        servidor = option("SQLSERVER_SERVIDOR", "DB_SERVER", r"localhost\SQLEXPRESS").strip()
        if "SQLSERVER_SERVIDOR" not in env and env.get("DB_PORT", "").strip():
            servidor += "," + env["DB_PORT"].strip()
        usuario = option("SQLSERVER_USUARIO", "DB_USER").strip()
        trusted = option("SQLSERVER_AUTENTICACION_WINDOWS", "DB_TRUSTED")
        if "SQLSERVER_USUARIO" in env and "SQLSERVER_AUTENTICACION_WINDOWS" not in env:
            trusted = "0" if usuario else "1"
        custom = env.get("SQLSERVER_CONNECTION_STRING", "").strip()
        attributes = parse_odbc(custom) if custom else {}
        # SQLSERVER_BASE permite aislar pruebas aunque exista una cadena personalizada.
        base = env.get("SQLSERVER_BASE", "").strip() or attributes.get("DATABASE") or env.get("DB_NAME", "RutaAccesible").strip()
        return cls(
            motor=motor, servidor=servidor, base_sql=base,
            usuario_sql=usuario, clave_sql=option("SQLSERVER_CLAVE", "DB_PASSWORD"),
            confiar_certificado=env_bool(option("SQLSERVER_CONFIAR_CERTIFICADO", "DB_TRUST_CERT", "1")),
            controlador_sql=option("SQLSERVER_DRIVER", "DB_DRIVER", "ODBC Driver 18 for SQL Server").strip(),
            cifrar_sql=env_bool(option("SQLSERVER_ENCRYPT", "DB_ENCRYPT", "yes")),
            autenticacion_windows=env_bool(trusted) if trusted else None,
            conexion_sql=custom,
            database=ROOT / env.get("FASTAPI_DATABASE_PATH", "data/ruta-accesible-fastapi.db"),
            legacy_database=ROOT / legacy if legacy else None,
            maps_key=env.get("GOOGLE_MAPS_API_KEY", "").strip(),
            map_id=env.get("GOOGLE_MAPS_MAP_ID", "").strip() or "DEMO_MAP_ID",
            admin_email=env.get("ADMIN_EMAIL", "").strip().casefold(),
            admin_password=env.get("ADMIN_PASSWORD", ""),
            app_origin=env.get("APP_ORIGIN", "").rstrip("/"),
            secure_cookie=env.get("NODE_ENV") == "production" or env.get("SECURE_COOKIE") == "1",
        )
