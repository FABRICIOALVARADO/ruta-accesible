-- En SSMS, conecta al motor de SQL Server 2022 y ejecuta este archivo primero.
USE [master];
GO
IF DB_ID(N'RutaAccesible') IS NULL
BEGIN
    CREATE DATABASE [RutaAccesible];
END;
GO
ALTER DATABASE [RutaAccesible] SET COMPATIBILITY_LEVEL = 160;
GO
USE [RutaAccesible];
GO
