"""Gold daily data for a period -> JSON file -> Dropbox. A new file starts the Power Automate flow.

Usage: python -m integrations.file_export.export_json --start 2024-03-01 [--days 7]
"""
import argparse
import json
from datetime import date, datetime, timedelta, timezone

import dropbox
from dropbox.files import WriteMode

from integrations import fabric_sql
from integrations.settings import env, load_config

JOB = load_config()["integrations"]["file_export"]


def period(start, days):
    first = date.fromisoformat(start)
    return first, first + timedelta(days=days - 1)


def build_payload(df, first, last, generated_at):
    rows = json.loads(df.to_json(orient="records", date_format="iso"))
    return {
        "title": JOB["title"],
        "period": {"start": first.isoformat(), "end": last.isoformat()},
        "generated_at": generated_at,
        "preview_rows": JOB["preview_rows"],
        "row_count": len(rows),
        "rows": [{**r, "date": r["date"][:10]} for r in rows],
    }


def read_period(first, last):
    sql = f"SELECT {', '.join(JOB['columns'])} FROM {JOB['source_view']} WHERE [date] BETWEEN ? AND ? ORDER BY [date]"
    return fabric_sql.query(sql, (first, last))


def upload(content, path):
    """Overwrite: rerunning the same period replaces the file, so the flow is not triggered twice."""
    dbx = dropbox.Dropbox(oauth2_refresh_token=env("DROPBOX_REFRESH_TOKEN"),
                          app_key=env("DROPBOX_APP_KEY"), app_secret=env("DROPBOX_APP_SECRET"))
    return dbx.files_upload(content, path, mode=WriteMode.overwrite)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--start", required=True, help="first day, YYYY-MM-DD")
    parser.add_argument("--days", type=int, default=JOB["default_days"])
    args = parser.parse_args()
    first, last = period(args.start, args.days)
    payload = build_payload(read_period(first, last), first, last, datetime.now(timezone.utc).isoformat(timespec="seconds"))
    path = f"{JOB['dropbox_folder']}/{JOB['file_name'].format(start=first, end=last)}"
    meta = upload(json.dumps(payload, indent=2).encode(), path)
    print(f"Uploaded {payload['row_count']} rows to Dropbox {meta.path_display}")


if __name__ == "__main__":
    main()
