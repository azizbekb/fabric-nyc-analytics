CREATE   PROCEDURE dbo.load_fact_weather_daily AS
BEGIN
    DELETE FROM dbo.FactWeatherDaily;
    INSERT INTO dbo.FactWeatherDaily (date_key, temp_max_c, temp_min_c, temp_mean_c, feels_like_c, temp_range_c,
                                      precipitation_mm, rain_mm, snowfall_cm, wind_max_kmh, weather_code,
                                      temp_bucket, is_rainy, is_snowy)
    SELECT
        YEAR(w.[date]) * 10000 + MONTH(w.[date]) * 100 + DAY(w.[date]),
        w.temperature_2m_max, w.temperature_2m_min, w.temperature_2m_mean, w.apparent_temperature_mean, w.temp_range_c,
        w.precipitation_sum, w.rain_sum, w.snowfall_sum, w.wind_speed_10m_max, CAST(w.weather_code AS int),
        w.temp_bucket, w.is_rainy, w.is_snowy
    FROM lh_silver.dbo.silver_weather_daily AS w;
END;

GO