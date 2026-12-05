CREATE TABLE [dbo].[FactWeatherDaily] (
    [date_key]         INT          NOT NULL,
    [temp_max_c]       FLOAT (53)   NULL,
    [temp_min_c]       FLOAT (53)   NULL,
    [temp_mean_c]      FLOAT (53)   NOT NULL,
    [feels_like_c]     FLOAT (53)   NULL,
    [temp_range_c]     FLOAT (53)   NULL,
    [precipitation_mm] FLOAT (53)   NOT NULL,
    [rain_mm]          FLOAT (53)   NULL,
    [snowfall_cm]      FLOAT (53)   NULL,
    [wind_max_kmh]     FLOAT (53)   NULL,
    [weather_code]     INT          NULL,
    [temp_bucket]      VARCHAR (10) NOT NULL,
    [is_rainy]         BIT          NOT NULL,
    [is_snowy]         BIT          NOT NULL
);


GO

ALTER TABLE [dbo].[FactWeatherDaily]
    ADD CONSTRAINT [FK_FactWeatherDaily_Date] FOREIGN KEY ([date_key]) REFERENCES [dbo].[DimDate] ([date_key]) NOT ENFORCED;


GO