# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {}
# META }

# CELL ********************

# Silver transform for Open-Meteo daily weather. Needs nb_lib_common.
from functools import reduce

from pyspark.sql import functions as F


def temp_bucket(column, buckets, hot_label):
    """buckets: ordered [label, upper_limit_c]; the first limit the value is below wins."""
    return reduce(lambda acc, b: acc.when(column < b[1], b[0]), buckets[1:],
                  F.when(column < buckets[0][1], buckets[0][0])).otherwise(hot_label)


def transform_weather(df, src):
    """Bronze daily rows (date as text) -> (silver with derived columns, quarantine)."""
    q = src["quality"]
    df = df.withColumn("date", F.to_date("date"))
    temp = F.col("temperature_2m_mean")
    valid, rejected = split_by_rules(df, [
        ("value_null", temp.isNull() | F.col("precipitation_sum").isNull()),
        ("temperature_out_of_range", (temp < q["min_temp_c"]) | (temp > q["max_temp_c"])),
        ("precipitation_negative", F.col("precipitation_sum") < 0),
    ])
    kept, duplicates = keep_first(valid, ["date"], [F.desc("load_ts")])
    silver = kept.withColumns({
        "temp_range_c": F.col("temperature_2m_max") - F.col("temperature_2m_min"),
        "temp_bucket": temp_bucket(temp, src["temp_buckets"], src["hot_label"]),
        "is_rainy": F.col("precipitation_sum") >= src["rain_day_mm"],
        "is_snowy": F.col("snowfall_sum") > 0,
    })
    return silver, rejected.unionByName(duplicates)

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
