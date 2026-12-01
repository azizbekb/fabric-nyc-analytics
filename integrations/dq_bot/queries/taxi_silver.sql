-- Silver profile, one row per pickup day: quality flag shares and the quarantine share.
SELECT s.pickup_date,
       s.trips_silver,
       COALESCE(q.trips_quarantine, 0) AS trips_quarantine,
       CAST(COALESCE(q.trips_quarantine, 0) AS float) / (s.trips_silver + COALESCE(q.trips_quarantine, 0)) AS quarantine_share,
       s.passenger_missing_share, s.outlier_share, s.void_share
FROM (
    SELECT t.pickup_date,
           COUNT(*) AS trips_silver,
           AVG(CASE WHEN t.is_passenger_count_missing = 1 THEN 1.0 ELSE 0.0 END) AS passenger_missing_share,
           AVG(CASE WHEN t.is_outlier = 1 THEN 1.0 ELSE 0.0 END) AS outlier_share,
           AVG(CASE WHEN t.is_void = 1 THEN 1.0 ELSE 0.0 END) AS void_share
    FROM lh_silver.dbo.silver_taxi_trips AS t
    GROUP BY t.pickup_date
) AS s
LEFT JOIN (
    SELECT r.pickup_date, COUNT(*) AS trips_quarantine
    FROM lh_silver.dbo.quarantine_taxi_trips AS r
    GROUP BY r.pickup_date
) AS q ON q.pickup_date = s.pickup_date;
