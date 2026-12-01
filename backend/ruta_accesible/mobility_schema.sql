-- Tablas del mapa de accesibilidad (T-SQL). Cada bloque termina con GO.

IF OBJECT_ID(N'dbo.map_junctions', N'U') IS NULL
CREATE TABLE dbo.map_junctions (
    id   INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    name NVARCHAR(120) NOT NULL,
    lat  FLOAT NOT NULL CHECK (lat BETWEEN -90 AND 90),
    lng  FLOAT NOT NULL CHECK (lng BETWEEN -180 AND 180),
    UNIQUE (lat, lng)
);
GO
IF OBJECT_ID(N'dbo.map_segments', N'U') IS NULL
CREATE TABLE dbo.map_segments (
    id       INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    name     NVARCHAR(120) NOT NULL CHECK (LEN(name) BETWEEN 3 AND 120),
    start_id INT NOT NULL REFERENCES dbo.map_junctions(id),
    end_id   INT NOT NULL REFERENCES dbo.map_junctions(id),
    is_demo  BIT NOT NULL DEFAULT 0,
    CHECK (start_id < end_id),
    UNIQUE (start_id, end_id)
);
GO
IF OBJECT_ID(N'dbo.segment_checks', N'U') IS NULL
CREATE TABLE dbo.segment_checks (
    id            INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    segment_id    INT NOT NULL REFERENCES dbo.map_segments(id),
    stairs        BIT NULL,
    crossing      NVARCHAR(10) NOT NULL CHECK (crossing IN ('ramp', 'level', 'step', 'unknown')),
    surface       NVARCHAR(10) NOT NULL CHECK (surface IN ('even', 'rough', 'unknown')),
    slope_percent FLOAT NULL CHECK (slope_percent BETWEEN 0 AND 100),
    width_cm      INT NULL CHECK (width_cm BETWEEN 20 AND 1000),
    notes         NVARCHAR(500) NOT NULL DEFAULT '',
    verified      BIT NOT NULL DEFAULT 0,
    checked_by    INT NULL REFERENCES dbo.users(id),
    checked_at    NVARCHAR(30) NOT NULL DEFAULT (CONVERT(NVARCHAR(30), CAST(SYSUTCDATETIME() AS DATETIME2(3)), 126) + 'Z'),
    CHECK (verified = 0 OR (checked_by IS NOT NULL AND stairs IS NOT NULL AND crossing <> 'unknown'
        AND surface <> 'unknown' AND slope_percent IS NOT NULL AND width_cm IS NOT NULL))
);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_segment_checks_latest' AND object_id = OBJECT_ID(N'dbo.segment_checks'))
CREATE INDEX idx_segment_checks_latest ON dbo.segment_checks(segment_id, id DESC);
GO
IF OBJECT_ID(N'dbo.report_locations', N'U') IS NULL
CREATE TABLE dbo.report_locations (
    report_id   INT NOT NULL PRIMARY KEY REFERENCES dbo.reports(id) ON DELETE CASCADE,
    segment_id  INT NULL REFERENCES dbo.map_segments(id),
    lat         FLOAT NOT NULL CHECK (lat BETWEEN -90 AND 90),
    lng         FLOAT NOT NULL CHECK (lng BETWEEN -180 AND 180),
    map_effect  NVARCHAR(10) NOT NULL DEFAULT 'hidden' CHECK (map_effect IN ('hidden', 'warning', 'closed')),
    reviewed_by INT NULL REFERENCES dbo.users(id),
    reviewed_at NVARCHAR(30) NULL,
    CHECK (map_effect = 'hidden' OR reviewed_by IS NOT NULL),
    CHECK (map_effect <> 'closed' OR segment_id IS NOT NULL)
);
GO
IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE name = N'idx_report_locations_segment' AND object_id = OBJECT_ID(N'dbo.report_locations'))
CREATE INDEX idx_report_locations_segment ON dbo.report_locations(segment_id);
GO
IF OBJECT_ID(N'dbo.place_access', N'U') IS NULL
CREATE TABLE dbo.place_access (
    place_id   INT NOT NULL PRIMARY KEY REFERENCES dbo.places(id) ON DELETE CASCADE,
    steps      INT NULL CHECK (steps BETWEEN 0 AND 99),
    door_cm    INT NULL CHECK (door_cm BETWEEN 20 AND 1000),
    toilet     NVARCHAR(10) NOT NULL CHECK (toilet IN ('yes', 'no', 'unknown')),
    entrance   NVARCHAR(10) NOT NULL CHECK (entrance IN ('ramp', 'level', 'step', 'unknown')),
    photo_url  NVARCHAR(500) NULL,
    notes      NVARCHAR(500) NOT NULL DEFAULT '',
    verified   BIT NOT NULL,
    checked_by INT NOT NULL REFERENCES dbo.users(id),
    checked_at NVARCHAR(30) NOT NULL DEFAULT (CONVERT(NVARCHAR(30), CAST(SYSUTCDATETIME() AS DATETIME2(3)), 126) + 'Z'),
    CHECK (verified = 0 OR (steps IS NOT NULL AND door_cm IS NOT NULL AND toilet <> 'unknown' AND entrance <> 'unknown'))
);
GO
IF OBJECT_ID(N'dbo.route_preferences', N'U') IS NULL
CREATE TABLE dbo.route_preferences (
    user_id       INT NOT NULL PRIMARY KEY REFERENCES dbo.users(id) ON DELETE CASCADE,
    avoid_stairs  BIT NOT NULL,
    avoid_rough   BIT NOT NULL,
    verified_only BIT NOT NULL,
    max_slope     FLOAT NULL CHECK (max_slope BETWEEN 1 AND 100),
    min_width     INT NULL CHECK (min_width BETWEEN 20 AND 1000)
);
GO
IF OBJECT_ID(N'dbo.curated_walks', N'U') IS NULL
CREATE TABLE dbo.curated_walks (
    id          INT IDENTITY(1,1) NOT NULL PRIMARY KEY,
    name        NVARCHAR(120) NOT NULL,
    description NVARCHAR(500) NOT NULL CHECK (LEN(description) BETWEEN 8 AND 500),
    start_id    INT NOT NULL REFERENCES dbo.map_junctions(id),
    end_id      INT NOT NULL REFERENCES dbo.map_junctions(id),
    is_demo     BIT NOT NULL DEFAULT 0,
    UNIQUE (name),
    CHECK (LEN(name) BETWEEN 3 AND 120),
    CHECK (start_id <> end_id)
);
GO
