from datetime import date

import pandas as pd

from integrations.file_export import export_json


def test_period_includes_both_ends():
    assert export_json.period("2024-02-27", 4) == (date(2024, 2, 27), date(2024, 3, 1))


def test_payload_is_json_friendly():
    df = pd.DataFrame({"date": [date(2024, 3, 1)], "trips": [91000], "pm25": [None]})
    payload = export_json.build_payload(df, date(2024, 3, 1), date(2024, 3, 7), "2026-12-01T10:00:00+00:00")
    assert payload["period"] == {"start": "2024-03-01", "end": "2024-03-07"}
    assert payload["rows"] == [{"date": "2024-03-01", "trips": 91000, "pm25": None}]
    assert payload["row_count"] == 1 and payload["preview_rows"] == export_json.JOB["preview_rows"]
