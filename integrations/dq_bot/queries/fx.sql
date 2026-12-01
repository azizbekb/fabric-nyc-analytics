-- Gold DimFX: one row per calendar day.
SELECT x.date_key, x.usd_per_eur, CAST(x.is_filled AS int) AS is_filled
FROM dbo.DimFX AS x;
