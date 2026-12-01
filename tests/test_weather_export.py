import pandas as pd

from integrations.weather_export import export_job


def test_points_are_local_midnight_and_nulls_become_none():
    df = pd.DataFrame({"date": ["2024-01-01", "2024-06-01"], "trips": [80000, None]})
    points = export_job.to_points(df, "America/New_York")
    assert [t.isoformat() for t in points["time"]] == ["2024-01-01T00:00:00-05:00", "2024-06-01T00:00:00-04:00"]
    assert points["trips"].tolist() == [80000, None]


def test_upsert_updates_every_column_but_the_key():
    sql = export_job.upsert_sql("weather_enriched", ["time", "trips", "pm25"])
    assert sql == ("INSERT INTO weather_enriched (time, trips, pm25) VALUES (%s, %s, %s) "
                   "ON CONFLICT (time) DO UPDATE SET trips = EXCLUDED.trips, pm25 = EXCLUDED.pm25")


def test_schema_uses_configured_tables():
    assert "CREATE TABLE IF NOT EXISTS weather_enriched" in export_job.SCHEMA
    assert "CREATE TABLE IF NOT EXISTS export_runs" in export_job.SCHEMA
