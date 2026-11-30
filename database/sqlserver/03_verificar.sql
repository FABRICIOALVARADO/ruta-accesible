-- Consulta de diagnóstico. Cambia RutaAccesible si configuraste otro nombre.
USE [RutaAccesible];
GO
SELECT @@VERSION AS version_servidor, DB_NAME() AS base_actual;
SELECT 'places' AS tabla, COUNT(*) AS registros FROM dbo.places
UNION ALL SELECT 'users', COUNT(*) FROM dbo.users
UNION ALL SELECT 'saved_routes', COUNT(*) FROM dbo.saved_routes
UNION ALL SELECT 'reports', COUNT(*) FROM dbo.reports
UNION ALL SELECT 'map_segments', COUNT(*) FROM dbo.map_segments;
SELECT id, name, address, is_demo, verified_at FROM dbo.places ORDER BY id;
