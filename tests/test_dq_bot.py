import great_expectations as gx
import pandas as pd
import pytest

from integrations.dq_bot import checks, report
from integrations.fabric_sql import decimals_to_float
from notebook_loader import ROOT

SUITES = ["taxi_gold", "taxi_daily", "air_quality"]
ROWS = [
    {"suite": "taxi_gold", "expectation": "expect_column_values_to_not_be_null", "column": "date_key", "success": True,
     "observed": None, "unexpected_count": 0, "element_count": 10, "examples": [], "error": None},
    {"suite": "air_quality", "expectation": "expect_column_mean_to_be_between", "column": "avg_value", "success": False,
     "observed": 31.234, "unexpected_count": None, "element_count": None, "examples": [], "error": None},
    {"suite": "air_quality", "expectation": "expect_column_values_to_be_between", "column": "avg_value", "success": False,
     "observed": None, "unexpected_count": 2, "element_count": 1500, "examples": [-1.0, -3.0], "error": None},
]


def test_select_all_suites_without_args():
    assert report.select_suites([], SUITES) == SUITES


def test_select_by_prefix():
    assert report.select_suites(["taxi"], SUITES) == ["taxi_gold", "taxi_daily"]
    assert report.select_suites(["air_quality"], SUITES) == ["air_quality"]


def test_select_unknown_suite_lists_available():
    with pytest.raises(ValueError, match="Available: taxi_gold"):
        report.select_suites(["nope"], SUITES)


def test_summary_counts_and_top_failures():
    text = report.format_summary(ROWS, top=1, generated_at="2026-12-01 10:00 UTC")
    assert "✅ taxi_gold: 1/1 passed" in text
    assert "❌ air_quality: 0/2 passed" in text
    assert "Top failures (1 of 2):" in text
    assert "observed 31.23" in text
    assert "rows break the rule" not in text


def test_failure_detail_with_rows():
    assert report.failure_detail(ROWS[2]) == "2 of 1,500 rows break the rule, e.g. [-1.0, -3.0]"


def test_html_report_marks_failures_and_escapes():
    page = report.html_report(ROWS + [{**ROWS[1], "error": "<bad>"}], "2026-12-01 10:00 UTC")
    assert page.count("FAILED") == 3 and "&lt;bad&gt;" in page and "<bad>" not in page


def test_config_placeholders_resolve():
    cfg = {"taxi": {"quality": {"max_fare_usd": 1000}}}
    assert checks.resolve({"column": "x", "max_value": "$taxi.quality.max_fare_usd"}, cfg) == {"column": "x", "max_value": 1000}


@pytest.mark.parametrize("name", list(checks.SUITES))
def test_every_suite_builds_and_has_a_query(name):
    gx.get_context(mode="ephemeral")  # a suite needs an active context
    suite = checks.build_suite(name, checks.SUITES[name], checks.CFG)
    assert len(suite.expectations) == len(checks.SUITES[name]["expectations"])
    assert (ROOT / checks.DQ["queries_folder"] / f"{name}.sql").exists()


def test_validate_reports_a_failing_share():
    df = pd.DataFrame({"pickup_date": range(182), "quarantine_share": 0.002, "outlier_share": 0.0,
                       "void_share": 0.02, "passenger_missing_share": [0.2] * 20 + [0.05] * 162})
    rows = checks.to_rows("taxi_silver", checks.validate("taxi_silver", df, checks.SUITES["taxi_silver"], checks.CFG))
    failed = [r for r in rows if not r["success"]]
    assert [(r["column"], r["unexpected_count"]) for r in failed] == [("passenger_missing_share", 20)]


def test_decimals_become_float():
    from decimal import Decimal
    df = decimals_to_float(pd.DataFrame({"a": [Decimal("1.50")], "b": ["x"]}))
    assert df["a"].dtype == float and df["b"].iloc[0] == "x"
