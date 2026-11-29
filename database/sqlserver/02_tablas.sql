-- Ruta Accesible | SQL Server 2022. Ejecutar en la base RutaAccesible.

IF OBJECT_ID(N'dbo.metadata', N'U') IS NULL
CREATE TABLE dbo.metadata (
    [key] nvarchar(80) PRIMARY KEY,
    [value] nvarchar(200) NOT NULL
);
GO

IF OBJECT_ID(N'dbo.districts', N'U') IS NULL
CREATE TABLE dbo.districts (
    [id] nvarchar(40) PRIMARY KEY,
    [name] nvarchar(120) NOT NULL UNIQUE
);
GO

IF OBJECT_ID(N'dbo.categories', N'U') IS NULL
CREATE TABLE dbo.categories (
    [id] nvarchar(40) PRIMARY KEY,
    [name] nvarchar(120) NOT NULL UNIQUE
);
GO

IF OBJECT_ID(N'dbo.facilities', N'U') IS NULL
CREATE TABLE dbo.facilities (
    [id] nvarchar(40) PRIMARY KEY,
    [name] nvarchar(120) NOT NULL UNIQUE
);
GO

IF OBJECT_ID(N'dbo.report_types', N'U') IS NULL
CREATE TABLE dbo.report_types (
    [id] nvarchar(40) PRIMARY KEY,
    [name] nvarchar(120) NOT NULL UNIQUE
);
GO

IF OBJECT_ID(N'dbo.report_statuses', N'U') IS NULL
CREATE TABLE dbo.report_statuses (
    [id] nvarchar(40) PRIMARY KEY,
    [name] nvarchar(120) NOT NULL UNIQUE
);
GO

IF OBJECT_ID(N'dbo.travel_modes', N'U') IS NULL
CREATE TABLE dbo.travel_modes (
    [id] nvarchar(40) PRIMARY KEY,
    [name] nvarchar(120) NOT NULL UNIQUE
);
GO

IF OBJECT_ID(N'dbo.users', N'U') IS NULL
CREATE TABLE dbo.users (
    [id] int IDENTITY(1,1) PRIMARY KEY,
    [name] nvarchar(80) NOT NULL CHECK(LEN(name) BETWEEN 2 AND 80),
    [email] nvarchar(160) COLLATE Latin1_General_100_CI_AS_SC NOT NULL UNIQUE,
    [password_hash] nvarchar(255) NOT NULL,
    [role] nvarchar(12) NOT NULL DEFAULT 'member' CHECK(role IN ('member', 'admin')),
    [created_at] datetime2(3) NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

IF OBJECT_ID(N'dbo.sessions', N'U') IS NULL
CREATE TABLE dbo.sessions (
    [token_hash] nvarchar(64) PRIMARY KEY,
    [user_id] int NOT NULL REFERENCES dbo.users(id) ON DELETE CASCADE,
    [expires_at] bigint NOT NULL
);
GO

IF OBJECT_ID(N'dbo.places', N'U') IS NULL
CREATE TABLE dbo.places (
    [id] int IDENTITY(1,1) PRIMARY KEY,
    [name] nvarchar(120) NOT NULL CHECK(LEN(name) BETWEEN 2 AND 120),
    [category_id] nvarchar(40) NOT NULL REFERENCES dbo.categories(id),
    [district_id] nvarchar(40) NOT NULL REFERENCES dbo.districts(id),
    [address] nvarchar(200) NOT NULL CHECK(LEN(address) BETWEEN 3 AND 200),
    [description] nvarchar(1500) NOT NULL CHECK(LEN(description) BETWEEN 10 AND 1500),
    [lat] float(53) NOT NULL CHECK(lat BETWEEN -90 AND 90),
    [lng] float(53) NOT NULL CHECK(lng BETWEEN -180 AND 180),
    [image] nvarchar(20) NOT NULL DEFAULT 'plaza' CHECK(image IN ('plaza','park','hill','shop','health','culture','cafe')),
    [is_demo] bit NOT NULL DEFAULT 1 CHECK(is_demo IN (0, 1)),
    [verified_at] datetime2(3) NULL,
    [archived_at] datetime2(3) NULL,
    CHECK(is_demo = 0 OR verified_at IS NULL)
);
GO

IF OBJECT_ID(N'dbo.place_facilities', N'U') IS NULL
CREATE TABLE dbo.place_facilities (
    [place_id] int NOT NULL REFERENCES dbo.places(id) ON DELETE CASCADE,
    [facility_id] nvarchar(40) NOT NULL REFERENCES dbo.facilities(id),
    PRIMARY KEY(place_id, facility_id)
);
GO

IF OBJECT_ID(N'dbo.favorites', N'U') IS NULL
CREATE TABLE dbo.favorites (
    [user_id] int NOT NULL REFERENCES dbo.users(id) ON DELETE CASCADE,
    [place_id] int NOT NULL REFERENCES dbo.places(id) ON DELETE CASCADE,
    PRIMARY KEY(user_id, place_id)
);
GO

IF OBJECT_ID(N'dbo.reviews', N'U') IS NULL
CREATE TABLE dbo.reviews (
    [id] int IDENTITY(1,1) PRIMARY KEY,
    [user_id] int NOT NULL REFERENCES dbo.users(id) ON DELETE CASCADE,
    [place_id] int NOT NULL REFERENCES dbo.places(id) ON DELETE CASCADE,
    [rating] int NOT NULL CHECK(rating BETWEEN 1 AND 5),
    [comment] nvarchar(1000) NOT NULL CHECK(LEN(comment) BETWEEN 5 AND 1000),
    [created_at] datetime2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
    UNIQUE(user_id, place_id)
);
GO

IF OBJECT_ID(N'dbo.reports', N'U') IS NULL
CREATE TABLE dbo.reports (
    [id] int IDENTITY(1,1) PRIMARY KEY,
    [user_id] int NOT NULL REFERENCES dbo.users(id),
    [place_id] int NULL REFERENCES dbo.places(id),
    [location] nvarchar(200) NULL CHECK(LEN(location) BETWEEN 3 AND 200),
    [type_id] nvarchar(40) NOT NULL REFERENCES dbo.report_types(id),
    [title] nvarchar(120) NOT NULL CHECK(LEN(title) BETWEEN 5 AND 120),
    [description] nvarchar(1500) NOT NULL CHECK(LEN(description) BETWEEN 10 AND 1500),
    [created_at] datetime2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
    CHECK(place_id IS NOT NULL OR location IS NOT NULL)
);
GO

IF OBJECT_ID(N'dbo.report_events', N'U') IS NULL
CREATE TABLE dbo.report_events (
    [id] int IDENTITY(1,1) PRIMARY KEY,
    [report_id] int NOT NULL REFERENCES dbo.reports(id) ON DELETE CASCADE,
    [status_id] nvarchar(40) NOT NULL REFERENCES dbo.report_statuses(id),
    [actor_id] int NOT NULL REFERENCES dbo.users(id),
    [changed_at] datetime2(3) NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

IF OBJECT_ID(N'dbo.saved_routes', N'U') IS NULL
CREATE TABLE dbo.saved_routes (
    [id] int IDENTITY(1,1) PRIMARY KEY,
    [user_id] int NOT NULL REFERENCES dbo.users(id) ON DELETE CASCADE,
    [name] nvarchar(120) NOT NULL CHECK(LEN(name) BETWEEN 2 AND 120),
    [origin] nvarchar(200) NOT NULL CHECK(LEN(origin) BETWEEN 3 AND 200),
    [destination] nvarchar(200) NOT NULL CHECK(LEN(destination) BETWEEN 3 AND 200),
    [mode_id] nvarchar(40) NOT NULL REFERENCES dbo.travel_modes(id),
    [created_at] datetime2(3) NOT NULL DEFAULT SYSUTCDATETIME()
);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id = OBJECT_ID(N'dbo.sessions') AND name = N'idx_sessions_expires')
    CREATE INDEX idx_sessions_expires ON dbo.sessions (expires_at);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id = OBJECT_ID(N'dbo.places') AND name = N'idx_places_catalog')
    CREATE INDEX idx_places_catalog ON dbo.places (district_id, category_id, archived_at);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id = OBJECT_ID(N'dbo.reviews') AND name = N'idx_reviews_place')
    CREATE INDEX idx_reviews_place ON dbo.reviews (place_id);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id = OBJECT_ID(N'dbo.reports') AND name = N'idx_reports_user')
    CREATE INDEX idx_reports_user ON dbo.reports (user_id);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id = OBJECT_ID(N'dbo.report_events') AND name = N'idx_report_events_latest')
    CREATE INDEX idx_report_events_latest ON dbo.report_events (report_id, id DESC);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id = OBJECT_ID(N'dbo.saved_routes') AND name = N'idx_routes_user')
    CREATE INDEX idx_routes_user ON dbo.saved_routes (user_id);
GO

IF OBJECT_ID(N'dbo.map_junctions', N'U') IS NULL
CREATE TABLE dbo.map_junctions (
    [id] int IDENTITY(1,1) PRIMARY KEY,
    [name] nvarchar(120) NOT NULL,
    [lat] float(53) NOT NULL CHECK (lat BETWEEN -90 AND 90),
    [lng] float(53) NOT NULL CHECK (lng BETWEEN -180 AND 180),
    UNIQUE (lat, lng)
);
GO

IF OBJECT_ID(N'dbo.map_segments', N'U') IS NULL
CREATE TABLE dbo.map_segments (
    [id] int IDENTITY(1,1) PRIMARY KEY,
    [name] nvarchar(120) NOT NULL CHECK (LEN(name) BETWEEN 3 AND 120),
    [start_id] int NOT NULL REFERENCES dbo.map_junctions(id),
    [end_id] int NOT NULL REFERENCES dbo.map_junctions(id),
    [is_demo] bit NOT NULL DEFAULT 0 CHECK (is_demo IN (0, 1)),
    CHECK (start_id < end_id),
    UNIQUE (start_id, end_id)
);
GO

IF OBJECT_ID(N'dbo.segment_checks', N'U') IS NULL
CREATE TABLE dbo.segment_checks (
    [id] int IDENTITY(1,1) PRIMARY KEY,
    [segment_id] int NOT NULL REFERENCES dbo.map_segments(id),
    [stairs] bit NULL CHECK (stairs IN (0, 1)),
    [crossing] nvarchar(12) NOT NULL CHECK (crossing IN ('ramp', 'level', 'step', 'unknown')),
    [surface] nvarchar(12) NOT NULL CHECK (surface IN ('even', 'rough', 'unknown')),
    [slope_percent] float(53) NULL CHECK (slope_percent BETWEEN 0 AND 100),
    [width_cm] int NULL CHECK (width_cm BETWEEN 20 AND 1000),
    [notes] nvarchar(500) NOT NULL DEFAULT '',
    [verified] bit NOT NULL DEFAULT 0 CHECK (verified IN (0, 1)),
    [checked_by] int NULL REFERENCES dbo.users(id),
    [checked_at] datetime2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
    CHECK (verified = 0 OR (checked_by IS NOT NULL AND stairs IS NOT NULL AND crossing <> 'unknown'
        AND surface <> 'unknown' AND slope_percent IS NOT NULL AND width_cm IS NOT NULL))
);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id = OBJECT_ID(N'dbo.segment_checks') AND name = N'idx_segment_checks_latest')
    CREATE INDEX idx_segment_checks_latest ON dbo.segment_checks (segment_id, id DESC);
GO

IF OBJECT_ID(N'dbo.report_locations', N'U') IS NULL
CREATE TABLE dbo.report_locations (
    [report_id] int PRIMARY KEY REFERENCES dbo.reports(id) ON DELETE CASCADE,
    [segment_id] int NULL REFERENCES dbo.map_segments(id),
    [lat] float(53) NOT NULL CHECK (lat BETWEEN -90 AND 90),
    [lng] float(53) NOT NULL CHECK (lng BETWEEN -180 AND 180),
    [map_effect] nvarchar(12) NOT NULL DEFAULT 'hidden' CHECK (map_effect IN ('hidden', 'warning', 'closed')),
    [reviewed_by] int NULL REFERENCES dbo.users(id),
    [reviewed_at] datetime2(3) NULL,
    CHECK (map_effect = 'hidden' OR reviewed_by IS NOT NULL),
    CHECK (map_effect <> 'closed' OR segment_id IS NOT NULL)
);
GO

IF NOT EXISTS (SELECT 1 FROM sys.indexes WHERE object_id = OBJECT_ID(N'dbo.report_locations') AND name = N'idx_report_locations_segment')
    CREATE INDEX idx_report_locations_segment ON dbo.report_locations (segment_id);
GO

IF OBJECT_ID(N'dbo.place_access', N'U') IS NULL
CREATE TABLE dbo.place_access (
    [place_id] int PRIMARY KEY REFERENCES dbo.places(id) ON DELETE CASCADE,
    [steps] int NULL CHECK (steps BETWEEN 0 AND 99),
    [door_cm] int NULL CHECK (door_cm BETWEEN 20 AND 1000),
    [toilet] nvarchar(12) NOT NULL CHECK (toilet IN ('yes', 'no', 'unknown')),
    [entrance] nvarchar(12) NOT NULL CHECK (entrance IN ('ramp', 'level', 'step', 'unknown')),
    [photo_url] nvarchar(500) NULL,
    [notes] nvarchar(500) NOT NULL DEFAULT '',
    [verified] bit NOT NULL CHECK (verified IN (0, 1)),
    [checked_by] int NOT NULL REFERENCES dbo.users(id),
    [checked_at] datetime2(3) NOT NULL DEFAULT SYSUTCDATETIME(),
    CHECK (verified = 0 OR ((steps IS NOT NULL AND door_cm IS NOT NULL AND toilet <> 'unknown' AND entrance <> 'unknown')))
);
GO

IF OBJECT_ID(N'dbo.route_preferences', N'U') IS NULL
CREATE TABLE dbo.route_preferences (
    [user_id] int PRIMARY KEY REFERENCES dbo.users(id) ON DELETE CASCADE,
    [avoid_stairs] bit NOT NULL CHECK (avoid_stairs IN (0, 1)),
    [avoid_rough] bit NOT NULL CHECK (avoid_rough IN (0, 1)),
    [verified_only] bit NOT NULL CHECK (verified_only IN (0, 1)),
    [max_slope] float(53) NULL CHECK (max_slope BETWEEN 1 AND 100),
    [min_width] int NULL CHECK (min_width BETWEEN 20 AND 1000)
);
GO

IF OBJECT_ID(N'dbo.curated_walks', N'U') IS NULL
CREATE TABLE dbo.curated_walks (
    [id] int IDENTITY(1,1) PRIMARY KEY,
    [name] nvarchar(120) NOT NULL UNIQUE CHECK (LEN(name) BETWEEN 3 AND 120),
    [description] nvarchar(1500) NOT NULL CHECK (LEN(description) BETWEEN 8 AND 500),
    [start_id] int NOT NULL REFERENCES dbo.map_junctions(id),
    [end_id] int NOT NULL REFERENCES dbo.map_junctions(id),
    [is_demo] bit NOT NULL DEFAULT 0 CHECK (is_demo IN (0, 1)),
    CHECK (start_id <> end_id)
);
GO
