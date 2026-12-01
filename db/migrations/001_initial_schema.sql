-- DalaSu application schema. Apply once to an empty PostgreSQL database.
BEGIN;
CREATE TABLE users (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email text NOT NULL CHECK (btrim(email) <> '' AND email = lower(btrim(email))),
    password_hash text NOT NULL CHECK (btrim(password_hash) <> ''),
    display_name text NOT NULL CHECK (btrim(display_name) <> ''),
    language_code text NOT NULL DEFAULT 'ru' CHECK (language_code IN ('ru', 'kk')),
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (email)
);

CREATE TABLE crops (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    code text NOT NULL UNIQUE,
    name_ru text NOT NULL,
    name_kk text NOT NULL,
    kc_initial numeric(5,3) NOT NULL CHECK (kc_initial BETWEEN 0 AND 3),
    kc_mid numeric(5,3) NOT NULL CHECK (kc_mid BETWEEN 0 AND 3),
    kc_end numeric(5,3) NOT NULL CHECK (kc_end BETWEEN 0 AND 3),
    initial_days integer NOT NULL CHECK (initial_days > 0),
    development_days integer NOT NULL CHECK (development_days > 0),
    mid_days integer NOT NULL CHECK (mid_days > 0),
    late_days integer NOT NULL CHECK (late_days > 0),
    root_depth_m numeric(5,3) NOT NULL CHECK (root_depth_m > 0),
    depletion_fraction numeric(4,3) NOT NULL CHECK (depletion_fraction > 0 AND depletion_fraction < 1),
    source text NOT NULL,
    version text NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE fields (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id bigint NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    name text NOT NULL CHECK (btrim(name) <> ''),
    area_ha numeric(12,4) NOT NULL CHECK (area_ha > 0),
    latitude numeric(9,6) NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude numeric(9,6) NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    elevation_m numeric(8,2),
    timezone text NOT NULL DEFAULT 'Asia/Almaty',
    archived_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX fields_user_idx ON fields(user_id);

-- Versioned effective root-zone soil estimates, not a global soil-type dictionary.
CREATE TABLE soil (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    field_id bigint NOT NULL REFERENCES fields(id) ON DELETE RESTRICT,
    texture text NOT NULL,
    field_capacity numeric(5,4) NOT NULL CHECK (field_capacity > 0 AND field_capacity <= 1),
    wilting_point numeric(5,4) NOT NULL CHECK (wilting_point >= 0 AND wilting_point < field_capacity),
    depth_m numeric(5,3) NOT NULL CHECK (depth_m > 0),
    source text NOT NULL,
    sampled_on date,
    created_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (id, field_id)
);
CREATE INDEX soil_field_idx ON soil(field_id, created_at DESC);

CREATE TABLE plantings (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    field_id bigint NOT NULL REFERENCES fields(id) ON DELETE RESTRICT,
    crop_id bigint NOT NULL REFERENCES crops(id) ON DELETE RESTRICT,
    soil_id bigint NOT NULL,
    planted_on date NOT NULL,
    ended_on date CHECK (ended_on >= planted_on),
    initial_depletion_mm numeric(9,3) NOT NULL CHECK (initial_depletion_mm >= 0),
    irrigation_efficiency numeric(4,3) NOT NULL DEFAULT 1 CHECK (irrigation_efficiency > 0 AND irrigation_efficiency <= 1),
    created_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (soil_id, field_id) REFERENCES soil(id, field_id) ON DELETE RESTRICT,
    UNIQUE (id, field_id),
    UNIQUE (field_id, planted_on)
);
-- MVP: one open, whole-field planting at a time.
CREATE UNIQUE INDEX plantings_open_field_idx ON plantings(field_id) WHERE ended_on IS NULL;
CREATE INDEX plantings_crop_idx ON plantings(crop_id);
CREATE INDEX plantings_soil_idx ON plantings(soil_id, field_id);

CREATE TABLE weather_daily (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    field_id bigint NOT NULL REFERENCES fields(id) ON DELETE RESTRICT,
    weather_date date NOT NULL,
    kind text NOT NULL CHECK (kind IN ('observed', 'forecast')),
    source text NOT NULL,
    issued_at timestamptz NOT NULL,
    fetched_at timestamptz NOT NULL DEFAULT now(),
    tmin_c numeric(6,2) NOT NULL CHECK (tmin_c BETWEEN -100 AND 70),
    tmax_c numeric(6,2) NOT NULL CHECK (tmax_c BETWEEN tmin_c AND 70),
    humidity_pct numeric(5,2) NOT NULL CHECK (humidity_pct BETWEEN 0 AND 100),
    wind_2m_ms numeric(7,3) NOT NULL CHECK (wind_2m_ms BETWEEN 0 AND 150),
    solar_radiation_mj_m2 numeric(8,3) NOT NULL CHECK (solar_radiation_mj_m2 BETWEEN 0 AND 100),
    precipitation_mm numeric(9,3) NOT NULL CHECK (precipitation_mm BETWEEN 0 AND 3000),
    et0_mm numeric(8,3) CHECK (et0_mm BETWEEN 0 AND 100),
    UNIQUE (field_id, weather_date, source, kind, issued_at),
    UNIQUE (id, field_id, weather_date)
);
CREATE INDEX weather_daily_lookup_idx ON weather_daily(field_id, weather_date, issued_at DESC);

CREATE TABLE recommendations (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    planting_id bigint NOT NULL,
    field_id bigint NOT NULL,
    weather_id bigint NOT NULL,
    target_date date NOT NULL,
    generated_at timestamptz NOT NULL DEFAULT now(),
    model_version text NOT NULL,
    method text NOT NULL CHECK (method IN ('fao56', 'hybrid')),
    fallback_reason text,
    irrigation_mm numeric(9,3) NOT NULL CHECK (irrigation_mm >= 0),
    depletion_mm numeric(9,3) NOT NULL CHECK (depletion_mm >= 0),
    effective_precipitation_mm numeric(9,3) NOT NULL CHECK (effective_precipitation_mm >= 0),
    etc_mm numeric(8,3) NOT NULL CHECK (etc_mm >= 0),
    explanation text NOT NULL,
    input_snapshot jsonb NOT NULL CHECK (jsonb_typeof(input_snapshot) = 'object'),
    FOREIGN KEY (planting_id, field_id) REFERENCES plantings(id, field_id) ON DELETE RESTRICT,
    FOREIGN KEY (weather_id, field_id, target_date) REFERENCES weather_daily(id, field_id, weather_date) ON DELETE RESTRICT,
    UNIQUE (id, planting_id)
);
CREATE INDEX recommendations_planting_date_idx ON recommendations(planting_id, target_date, generated_at DESC, id DESC);
CREATE INDEX recommendations_weather_idx ON recommendations(weather_id, field_id, target_date);

CREATE TABLE irrigation_logs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    planting_id bigint NOT NULL REFERENCES plantings(id) ON DELETE RESTRICT,
    recommendation_id bigint,
    occurred_at timestamptz NOT NULL,
    applied_mm numeric(9,3) NOT NULL CHECK (applied_mm > 0),
    efficiency numeric(4,3) NOT NULL CHECK (efficiency > 0 AND efficiency <= 1),
    notes text,
    created_at timestamptz NOT NULL DEFAULT now(),
    FOREIGN KEY (recommendation_id, planting_id) REFERENCES recommendations(id, planting_id) ON DELETE RESTRICT
);
CREATE INDEX irrigation_logs_planting_time_idx ON irrigation_logs(planting_id, occurred_at);
CREATE INDEX irrigation_logs_recommendation_idx ON irrigation_logs(recommendation_id, planting_id);
COMMIT;
