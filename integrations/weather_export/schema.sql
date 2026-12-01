-- Time-series schema in Postgres + TimescaleDB (Neon). Safe to run on every export.
CREATE EXTENSION IF NOT EXISTS timescaledb;

CREATE TABLE IF NOT EXISTS {target_table} (
    time             timestamptz PRIMARY KEY,
    day_name         text,
    is_weekend       boolean,
    temp_mean_c      double precision,
    temp_max_c       double precision,
    temp_min_c       double precision,
    feels_like_c     double precision,
    temp_range_c     double precision,
    temp_bucket      text,
    precipitation_mm double precision,
    rain_mm          double precision,
    snowfall_cm      double precision,
    wind_max_kmh     double precision,
    weather_code     integer,
    is_rainy         boolean,
    is_snowy         boolean,
    trips            integer,
    clean_trips      integer,
    revenue_usd      double precision,
    avg_fare_usd     double precision,
    avg_duration_min double precision,
    pm25             double precision,
    no2              double precision,
    o3               double precision
);

SELECT create_hypertable('{target_table}', 'time', if_not_exists => TRUE);

CREATE TABLE IF NOT EXISTS {runs_table} (
    run_at       timestamptz PRIMARY KEY,
    rows_written integer NOT NULL,
    first_day    date,
    last_day     date
);
