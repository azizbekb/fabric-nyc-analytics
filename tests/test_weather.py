from notebook_loader import load_libs

lib = load_libs("nb_lib_common", "nb_lib_weather")

SCHEMA = ("date string, temperature_2m_max double, temperature_2m_min double, temperature_2m_mean double, "
          "precipitation_sum double, snowfall_sum double, load_ts string")
ROWS = [
    ("2024-01-01", 7.5, -1.3, 3.3, 0.1, 0.0, "t1"),     # cold, dry
    ("2024-01-02", 5.6, -4.4, -0.5, 0.0, 0.0, "t1"),    # freezing
    ("2024-01-09", 12.0, 6.0, 9.0, 52.3, 0.0, "t1"),    # rainy
    ("2024-06-21", 34.0, 24.0, 29.0, 0.0, 0.0, "t1"),   # hot
    ("2024-01-10", 9.0, 2.0, None, 0.0, 0.0, "t1"),     # null temperature
    ("2024-01-11", 9.0, 2.0, 80.0, 0.0, 0.0, "t1"),     # impossible temperature
    ("2024-01-01", 7.5, -1.3, 3.3, 0.1, 0.0, "t0"),     # older duplicate
]


def test_weather(spark, config):
    silver, quarantine = lib.transform_weather(spark.createDataFrame(ROWS, SCHEMA), config["weather"])
    days = {r.date.isoformat(): r for r in silver.collect()}
    assert sorted(days) == ["2024-01-01", "2024-01-02", "2024-01-09", "2024-06-21"]
    assert [days[d].temp_bucket for d in sorted(days)] == ["cold", "freezing", "cold", "hot"]
    assert days["2024-01-09"].is_rainy and not days["2024-01-01"].is_rainy
    assert days["2024-01-01"].temp_range_c == 8.8
    assert sorted(r.reject_reason for r in quarantine.collect()) == ["duplicate", "temperature_out_of_range", "value_null"]
