-- Gold FactAirQualityDaily: one row per day, monitor and pollutant.
SELECT a.date_key, a.location_id, a.parameter, a.avg_value, a.min_value, a.max_value,
       CAST(a.is_low_coverage AS int) AS is_low_coverage
FROM dbo.FactAirQualityDaily AS a;
