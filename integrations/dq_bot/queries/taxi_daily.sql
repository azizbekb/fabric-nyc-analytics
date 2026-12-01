-- Gold, one row per day: city-wide trips and fares with the day's FX rate.
SELECT f.date_key,
       SUM(f.trips) AS trips,
       SUM(f.total_amount_usd) AS revenue_usd,
       SUM(f.avg_fare_usd * f.clean_trips) / NULLIF(SUM(f.clean_trips), 0) AS avg_fare_usd,
       MAX(x.usd_per_eur) AS usd_per_eur
FROM dbo.FactTaxiDaily AS f
LEFT JOIN dbo.DimFX AS x ON x.date_key = f.date_key
GROUP BY f.date_key;
