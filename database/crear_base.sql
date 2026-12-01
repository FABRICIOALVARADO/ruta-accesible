-- Ejecuta este script UNA vez en SQL Server Management Studio (o con sqlcmd) antes de iniciar la aplicación.
-- La aplicación crea las tablas y los datos de ejemplo por sí sola al arrancar.

IF DB_ID(N'RutaAccesible') IS NULL
    CREATE DATABASE RutaAccesible COLLATE Modern_Spanish_100_CI_AI;
GO

-- Base exclusiva para las pruebas automáticas (solo si vas a ejecutar `npm test`).
IF DB_ID(N'RutaAccesible_Test') IS NULL
    CREATE DATABASE RutaAccesible_Test COLLATE Modern_Spanish_100_CI_AI;
GO

-- OPCIONAL: usuario propio para la aplicación (requiere autenticación mixta en el servidor).
-- Cambia la contraseña antes de ejecutarlo.
/*
USE master;
CREATE LOGIN ruta_app WITH PASSWORD = 'CambiaEstaClave_123!', CHECK_POLICY = ON;
GO
USE RutaAccesible;
CREATE USER ruta_app FOR LOGIN ruta_app;
ALTER ROLE db_owner ADD MEMBER ruta_app;
GO
*/
