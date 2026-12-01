# Ruta Accesible

Ruta Accesible ayuda a planificar desplazamientos por Huancayo, El Tambo y Chilca. El mapa permite comparar el camino más corto con otro que toma en cuenta los escalones, la pendiente y el ancho registrados en cada tramo. Las fichas de los lugares indican qué facilidades se conocen y cuáles siguen pendientes de verificación.

Incluye 15 fichas iniciales, la página **Descubrir**, páginas por distrito, categorías y un mapa en cada ficha. Los seis lugares incorporados incluyen Catedral, La Merced, Torre Torre, Feria Dominical, Mercado Modelo y UNCP. Las [fuentes y límites del catálogo](docs/lugares.md) distinguen datos reales, ejemplos y accesibilidad pendiente.

Con una cuenta puedes guardar y editar tus recorridos, marcar lugares favoritos y reportar una barrera. El equipo de revisión comprueba los avisos y actualiza el mapa cuando un tramo queda cerrado o vuelve a estar disponible. El recorrido entre la plaza Constitución y Huamanmarca usa mediciones de demostración.

## Inicio en Windows

Requisitos: Git, Python 3.13, Node.js 24.15 o posterior de la serie 24, SQL Server 2022 y **ODBC Driver 18 for SQL Server**. SSMS permite ejecutar los scripts SQL.

Si tienes SSMS pero aún no tienes servidor, instala el **motor** [SQL Server 2022 Express desde Microsoft](https://www.microsoft.com/en-us/download/details.aspx?id=108838). En el instalador elige una nueva instancia `SQLEXPRESS` y autenticación de Windows. La instalación del motor requiere permisos de administrador de Windows; tener SSMS instalado por sí solo no crea un servidor.

```powershell
git clone https://github.com/FABRICIOALVARADO/ruta-accesible.git
cd ruta-accesible
Copy-Item .env.example .env
```

Edita `.env`: indica tu instancia en `SQLSERVER_SERVIDOR` (por ejemplo `localhost\SQLEXPRESS`) y la base en `SQLSERVER_BASE`. Deja usuario y clave vacíos para autenticación de Windows. Para autenticación SQL, configura ambos solo en `.env`, que Git ignora. Define `ADMIN_EMAIL` y `ADMIN_PASSWORD` (mínimo 12 caracteres) para crear la cuenta administradora inicial; las cuentas registradas en la web tienen rol usuario.

También se acepta la configuración `DB_*` de la edición anterior (`DB_SERVER`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_TRUSTED`, `DB_DRIVER`, `DB_ENCRYPT` y `DB_TRUST_CERT`). Si aparecen ambos formatos, tienen prioridad las variables `SQLSERVER_*`. La cadena completa `SQLSERVER_CONNECTION_STRING` se admite para conexiones personalizadas; no la publiques ni la mezcles con datos de otra instancia. Se conservan `database/crear_base.sql` y el documento SQL aportado en `database/2.pdf`.

En SSMS ejecuta `database/sqlserver/01_crear_base.sql` y luego `02_tablas.sql` dentro de `RutaAccesible`. Si cambiaste el nombre de la base, ajusta el primer script y selecciona esa base antes del segundo. El inicio también puede crear la base si tu cuenta tiene permisos. Conserva una copia de tus datos antes de migrar una instalación anterior: el primer inicio importa la base FastAPI SQLite existente o la antigua edición Node cuando corresponde, sin borrar el origen.

```powershell
.\iniciar.cmd
```

El iniciador crea `.venv`, instala dependencias, compila Angular y abre [la aplicación](http://127.0.0.1:3001). La [documentación de la API](http://127.0.0.1:3001/docs) está en `/docs`. Para preparar sin abrirla: `python -m scripts.iniciar --solo-preparar`.

Para crear y comprobar la base después de instalar el motor, ejecuta `verificar-bd.cmd`. También puedes ejecutar `.venv\Scripts\python.exe -m scripts.verificar_bd --preparar`: prepara el esquema y muestra la versión real y cantidades de registros. En SSMS conecta a `localhost\SQLEXPRESS` con autenticación de Windows y abre `database/sqlserver/03_verificar.sql`. El enlace **Estado de la base de datos**, en el pie de la web, muestra el motor realmente conectado.

SQL Server es el motor predeterminado. SQLite se conserva para pruebas aisladas y migración; no se usa automáticamente si SQL Server falla. `SQLSERVER_CONFIAR_CERTIFICADO=1` sirve para desarrollo local; con un certificado válido configura `0`. Google Maps es opcional: sin clave se conserva el mapa Leaflet y la comparación sobre la red registrada. Las estimaciones y los datos de demostración no certifican accesibilidad real.

## Organización y comprobaciones

FastAPI está en `backend/ruta_accesible`: `controllers` contiene los routers, `schemas` valida entradas, `models` define las respuestas de recorridos, `interfaces` declara contratos, `services` aplica reglas y `repositories` accede a datos. `config.py` lee el entorno y `database.py` prepara la conexión y los datos. Angular separa páginas, componentes compartidos, interfaces TypeScript y servicios en `frontend/src/app`; Bootstrap aporta la base visual.

```powershell
.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
.venv\Scripts\python.exe -m unittest discover -s backend/tests -v
npm --prefix frontend ci
npm run build
$env:PATH = "$PWD\.venv\Scripts;$env:PATH"
npm --prefix frontend exec -- playwright install chromium
npm --prefix frontend run test:e2e
```

Las pruebas de API usan bases SQLite temporales por defecto. Para probar **SQL Server 2022**, configura la instancia y credenciales mediante variables de entorno, establece `$env:RUTA_PRUEBAS_SQLSERVER='1'` y repite las pruebas. La cuenta necesita crear bases de prueba; estas usan nombres `RutaPrueba_*` y se deben eliminar del servidor de pruebas cuando termines. Para las pruebas de navegador sobre SQL Server usa además `$env:RUTA_E2E_ENGINE='sqlserver'` (base `RutaPruebaNavegador`). No apuntes las pruebas a datos reales.

`.github/workflows/verificar.yml` es YAML: describe las comprobaciones automáticas de GitHub Actions. Compila Angular, prueba la API y el navegador con un SQL Server 2022 temporal y prepara un paquete Windows. La contraseña visible allí pertenece exclusivamente al contenedor desechable de pruebas, no a una cuenta real. Los resultados se consultan en la pestaña **Actions**; ejecutar el proyecto localmente no requiere editar ese YAML.
