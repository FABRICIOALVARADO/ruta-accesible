# Ruta Accesible

¿Cómo llegar de la plaza Constitución a Huamanmarca si necesitas evitar los escalones? Ruta Accesible permite comparar el camino más corto con otro que toma en cuenta el ancho de las veredas, la pendiente y las barreras registradas. El directorio reúne lugares de Huancayo, El Tambo y Chilca.


## Base de datos: SQL Server 2022

La API usa SQL Server mediante `pyodbc`.

1. Instala el **ODBC Driver 18 for SQL Server** y activa TCP/IP en SQL Server Configuration Manager (reinicia el servicio).
   Si usas usuario y contraseña, el servidor debe tener autenticación mixta.
2. Ejecuta `database/crear_base.sql` una vez para crear la base `RutaAccesible`.
3. Copia `.env.example` a `.env` y completa `DB_SERVER`, `DB_USER` y `DB_PASSWORD` (o `DB_TRUSTED=1`).
4. Inicia con `iniciar.cmd` o `npm start`. Al arrancar se crean las tablas, los catálogos y los datos de ejemplo.

Pruebas: crea `RutaAccesible_Test`, define `TEST_SQLSERVER_CONNECTION_STRING` y ejecuta `npm test`.
Sin esa variable las pruebas con base de datos se omiten. Los flujos de GitHub Actions y Playwright (`frontend/e2e`)
aún asumen SQLite y necesitan una instancia de SQL Server antes de usarse.
