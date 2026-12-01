-- Gold FactTaxiDaily: one row per day and pickup zone.
SELECT f.date_key, f.zone_id, f.trips, f.clean_trips, f.total_amount_usd, f.total_amount_eur,
       f.avg_fare_usd, f.avg_distance_mi, f.avg_duration_min
FROM dbo.FactTaxiDaily AS f;
