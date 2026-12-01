-- Esquema de Ruta Accesible para SQL Server 2022 (T-SQL).
-- Cada bloque termina con GO; la aplicación los ejecuta uno por uno y es seguro repetirlos.

IF OBJECT_ID(N'dbo.metadata', N'U') IS NULL
CREATE TABLE dbo.metadata (
    [key]   NVARCHAR(100) NOT NULL PRIMARY KEY,
    [value] NVARCHAR(200) NOT NULL
);
GO
IF OBJECT_ID(N'dbo.districts', N'U') IS NULL
CREATE TABLE dbo.districts (
    id   NVARCHAR(40)  NOT NULL PRIMARY KEY,
    name NVARCHAR(120) NOT NULL UNIQUE
);
GO
IF OBJECT_ID(N'dbo.categories', N'U') IS NULL
CREATE TABLE dbo.categories (
    id   NVARCHAR(40)  NOT NULL PRIMARY KEY,
    name NVARCHAR(120) NOT NULL UNIQUE
);
GO
IF OBJECT_ID(N'dbo.facilities', N'U') IS NULL
CREATE TABLE dbo.facilities (
    id   NVARCHAR(40)  NOT NULL PRIMARY KEY,
    name NVARCHAR(120) NOT NULL UNIQUE
);
GO
IF OBJECT_ID(N'dbo.report_types', N'U') IS NULL
CREATE TABLE dbo.report_types (
    id   NVARCHAR(40)  NOT NULL PRIMARY KEY,
    name NVARCHAR(120) NOT NULL UNIQUE
);
GO
IF OBJECT_ID(N'dbo.report_statuses', N'U') IS NULL
CREATE TABLE dbo.report_statuses (
    id   NVARCHAR(40)  NOT NULL PRIMARY KEY,
    name NVARCHAR(120) NOT NULL UNIQUE
);
GO
IF OBJECT_ID(N'dbo.travel_modes', N'U') IS NULL
CREATE TABLE dbo.travel_modes (
    id   NVARCHAR(40)  NOT NULL PRIMARY KEY,
    name NVARCHAR(120) NOT NULL UNIQUE
);
GO
IF OBJECT_ID(N'dbo.users', N'U') IS NULL
CREATE TABLE dbo.users (
    id            INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    name          NVARCHAR(80)  NOT NULL CHECK (LEN(name) BETWEEN 2 AND 80),
    email         NVARCHAR(160) COLLATE SQL_Latin1_General_CP1_CI_AS NOT NULL UNIQUE,
    password_hash NVARCHAR(200) NOT NULL,
    role          NVARCHAR(10)  NOT NULL DEFAULT 'member' CHECK (role IN ('member', 'admin')),
    created_at    NVARCHAR(30)  NOT NULL DEFAULT (CONVERT(NVARCHAR(30), CAST(SYSUTCDATETIME() AS DATETIME2(3)), 126) + 'Z')
);
GO
IF OBJECT_ID(N'dbo.sessions', N'U') IS NULL
CREATE TABLE dbo.sessions (
    token_hash NVARCHAR(64) NOT NULL PRIMARY KEY,
    user_id    INT    NOT NULL REFERENCES dbo.users(id) ON DELETE CASCADE,
    expires_at BIGINT NOT NULL
);
GO
IF OBJECT_ID(N'dbo.places', N'U') IS NULL
CREATE TABLE dbo.places (
    id          INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    name        NVARCHAR(120)  NOT NULL CHECK (LEN(name) BETWEEN 2 AND 120),
    category_id NVARCHAR(40)   NOT NULL REFERENCES dbo.categories(id),
    district_id NVARCHAR(40)   NOT NULL REFERENCES dbo.districts(id),
    address     NVARCHAR(200)  NOT NULL CHECK (LEN(address) BETWEEN 3 AND 200),
    description NVARCHAR(1500) NOT NULL CHECK (LEN(description) BETWEEN 10 AND 1500),
    lat         FLOAT NOT NULL CHECK (lat BETWEEN -90 AND 90),
    lng         FLOAT NOT NULL CHECK (lng BETWEEN -180 AND 180),
    image       NVARCHAR(20) NOT NULL DEFAULT 'plaza' CHECK (image IN ('plaza','park','hill','shop','health','culture','cafe')),
    is_demo     BIT NOT NULL DEFAULT 1,
    verified_at NVARCHAR(30) NULL,
    archived_at NVARCHAR(30) NULL,
    CHECK (is_demo = 0 OR verified_at IS NULL)
);
GO
IF OBJECT_ID(N'dbo.place_facilities', N'U') IS NULL
CREATE TABLE dbo.place_facilities (
    place_id    INT          NOT NULL REFERENCES dbo.places(id) ON DELETE CASCADE,
    facility_id NVARCHAR(40) NOT NULL REFERENCES dbo.facilities(id),
    PRIMARY KEY (place_id, facility_id)
);
GO
IF OBJECT_ID(N'dbo.favorites', N'U') IS NULL
CREATE TABLE dbo.favorites (
    user_id  INT NOT NULL REFERENCES dbo.users(id)  ON DELETE CASCADE,
    place_id INT NOT NULL REFERENCES dbo.places(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, place_id)
);
GO
IF OBJECT_ID(N'dbo.reviews', N'U') IS NULL
CREATE TABLE dbo.reviews (
    id         INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    user_id    INT NOT NULL REFERENCES dbo.users(id)  ON DELETE CASCADE,
    place_id   INT NOT NULL REFERENCES dbo.places(id) ON DELETE CASCADE,
    rating     INT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment    NVARCHAR(1000) NOT NULL CHECK (LEN(comment) BETWEEN 5 AND 1000),
    created_at NVARCHAR(30) NOT NULL DEFAULT (CONVERT(NVARCHAR(30), CAST(SYSUTCDATETIME() AS DATETIME2(3)), 126) + 'Z'),
    UNIQUE (user_id, place_id)
);
GO
IF OBJECT_ID(N'dbo.reports', N'U') IS NULL
CREATE TABLE dbo.reports (
    id          INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    user_id     INT NOT NULL REFERENCES dbo.users(id),
    place_id    INT NULL REFERENCES dbo.places(id),
    location    NVARCHAR(200) NULL CHECK (LEN(location) BETWEEN 3 AND 200),
    type_id     NVARCHAR(40) NOT NULL REFERENCES dbo.report_types(id),
    title       NVARCHAR(120) NOT NULL CHECK (LEN(title) BETWEEN 5 AND 120),
    description NVARCHAR(1500) NOT NULL CHECK (LEN(description) BETWEEN 10 AND 1500),
    created_at  NVARCHAR(30) NOT NULL DEFAULT (CONVERT(NVARCHAR(30), CAST(SYSUTCDATETIME() AS DATETIME2(3)), 126) + 'Z'),
    CHECK (place_id IS NOT NULL OR location IS NOT NULL)
);
GO
-- El estado actual se obtiene del último movimiento del reporte.
IF OBJECT_ID(N'dbo.report_events', N'U') IS NULL
CREATE TABLE dbo.report_events (
    id         INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    report_id  INT NOT NULL REFERENCES dbo.reports(id) ON DELETE CASCADE,
    status_id  NVARCHAR(40) NOT NULL REFERENCES dbo.report_statuses(id),
    actor_id   INT NOT NULL REFERENCES dbo.users(id),
    changed_at NVARCHAR(30) NOT NULL DEFAULT (CONVERT(NVARCHAR(30), CAST(SYSUTCDATETIME() AS DATETIME2(3)), 126) + 'Z')
);
GO
IF OBJECT_ID(N'dbo.saved_routes', N'U') IS NULL
CREATE TABLE dbo.saved_routes (
    id          INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    user_id     INT NOT NULL REFERENCES dbo.users(id) ON DELETE CASCADE,
    name        NVARCHAR(120) NOT NULL CHECK (LEN(name) BETWEEN 2 AND 120),
    origin      NVARCHAR(200) NOT NULL CHECK (LEN(origin) BETWEEN 3 AND 200),
    destination NVARCHAR(200) NOT NULL CHECK (LEN(destination) BETWEEN 3 AND 200),
    mode_id     NVARCHAR(40) NOT NULL REFERENCES dbo.travel_modes(id),
    created_at  NVARCHAR(30) NOT NULL DEFAULT (CONVERT(NVARCHAR(30), CAST(SYSUTCDATETIME() AS DATETIME2(3)), 126) + 'Z')
);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_sessions_expires' AND object_id = OBJECT_ID(N'dbo.sessions'))
CREATE INDEX idx_sessions_expires ON dbo.sessions(expires_at);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_places_catalog' AND object_id = OBJECT_ID(N'dbo.places'))
CREATE INDEX idx_places_catalog ON dbo.places(district_id, category_id, archived_at);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_reviews_place' AND object_id = OBJECT_ID(N'dbo.reviews'))
CREATE INDEX idx_reviews_place ON dbo.reviews(place_id);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_reports_user' AND object_id = OBJECT_ID(N'dbo.reports'))
CREATE INDEX idx_reports_user ON dbo.reports(user_id);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_report_events_latest' AND object_id = OBJECT_ID(N'dbo.report_events'))
CREATE INDEX idx_report_events_latest ON dbo.report_events(report_id, id DESC);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_routes_user' AND object_id = OBJECT_ID(N'dbo.saved_routes'))
CREATE INDEX idx_routes_user ON dbo.saved_routes(user_id);
GO
