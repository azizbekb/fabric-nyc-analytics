"""External job: Fabric Gold weather view -> TimescaleDB. Upsert by day, so a rerun never duplicates points."""
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import psycopg

from integrations import fabric_sql
from integrations.settings import env, load_config

CFG = load_config()
JOB = CFG["integrations"]["weather_export"]
SCHEMA = (Path(__file__).parent / "schema.sql").read_text().format(**JOB)


def to_points(df, tz):
    """One point per local day: the date becomes midnight in the weather location's time zone."""
    points = df.rename(columns={"date": "time"})
    points["time"] = pd.to_datetime(points["time"]).dt.tz_localize(tz)
    return points.astype(object).where(points.notna(), None)


def upsert_sql(table, columns):
    updates = ", ".join(f"{c} = EXCLUDED.{c}" for c in columns if c != "time")
    return (f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({', '.join(['%s'] * len(columns))}) "
            f"ON CONFLICT (time) DO UPDATE SET {updates}")


def write(points):
    with psycopg.connect(env("TIMESERIES_DB_URL")) as conn:
        conn.execute(SCHEMA)
        with conn.cursor() as cur:
            cur.executemany(upsert_sql(JOB["target_table"], list(points.columns)), points.itertuples(index=False))
        conn.execute(f"INSERT INTO {JOB['runs_table']} (run_at, rows_written, first_day, last_day) VALUES (%s, %s, %s, %s)",
                     (datetime.now(timezone.utc), len(points), points["time"].min().date(), points["time"].max().date()))


def main():
    df = fabric_sql.query(f"SELECT * FROM {JOB['source_view']}")
    points = to_points(df, CFG["weather"]["timezone"])
    write(points)
    print(f"Upserted {len(points)} daily points into {JOB['target_table']} "
          f"({points['time'].min():%Y-%m-%d} .. {points['time'].max():%Y-%m-%d})")


if __name__ == "__main__":
    main()
