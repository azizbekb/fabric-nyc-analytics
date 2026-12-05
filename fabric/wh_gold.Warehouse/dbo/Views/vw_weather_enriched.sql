-- One row per day: weather plus the day's taxi activity and air quality (low-coverage days excluded).
-- Read by the external jobs (weather export, JSON export) and by the data quality bot.
CREATE   VIEW dbo.vw_weather_enriched AS
SELECT
    d.[date], d.day_name, d.is_weekend,
    w.temp_mean_c, w.temp_max_c, w.temp_min_c, w.feels_like_c, w.temp_range_c, w.temp_bucket,
    w.precipitation_mm, w.rain_mm, w.snowfall_cm, w.wind_max_kmh, w.weather_code, w.is_rainy, w.is_snowy,
    t.trips, t.clean_trips, t.revenue_usd, t.avg_fare_usd, t.avg_duration_min,
    a.pm25, a.no2, a.o3
FROM dbo.FactWeatherDaily AS w
JOIN dbo.DimDate AS d ON d.date_key = w.date_key
LEFT JOIN (
    SELECT
        f.date_key,
        SUM(f.trips) AS trips,
        SUM(f.clean_trips) AS clean_trips,
        SUM(f.total_amount_usd) AS revenue_usd,
        CAST(SUM(f.avg_fare_usd * f.clean_trips) / NULLIF(SUM(f.clean_trips), 0) AS decimal(10, 2)) AS avg_fare_usd,
        CAST(SUM(f.avg_duration_min * f.clean_trips) / NULLIF(SUM(f.clean_trips), 0) AS decimal(10, 2)) AS avg_duration_min
    FROM dbo.FactTaxiDaily AS f
    GROUP BY f.date_key
) AS t ON t.date_key = w.date_key
LEFT JOIN (
    SELECT
        q.date_key,
        AVG(CASE WHEN q.parameter = 'pm25' THEN q.avg_value END) AS pm25,
        AVG(CASE WHEN q.parameter = 'no2' THEN q.avg_value END) AS no2,
        AVG(CASE WHEN q.parameter = 'o3' THEN q.avg_value END) AS o3
    FROM dbo.FactAirQualityDaily AS q
    WHERE q.is_low_coverage = 0
    GROUP BY q.date_key
) AS a ON a.date_key = w.date_key;

GO