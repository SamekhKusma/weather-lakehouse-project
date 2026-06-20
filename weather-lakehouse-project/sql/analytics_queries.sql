-- Weather Lakehouse Analytics Queries

-- 1. Latest available weather date
SELECT MAX(weather_date) AS latest_weather_date
FROM daily_city_weather;

-- 2. Average temperature by city
SELECT
    city_name,
    ROUND(AVG(avg_temperature_f), 2) AS avg_temperature_f
FROM daily_city_weather
GROUP BY city_name
ORDER BY avg_temperature_f DESC;

-- 3. Rainfall by city
SELECT
    city_name,
    ROUND(SUM(precipitation_mm), 2) AS total_precipitation_mm
FROM daily_city_weather
GROUP BY city_name
ORDER BY total_precipitation_mm DESC;

-- 4. Extreme heat days
SELECT
    weather_date,
    city_name,
    max_temperature_f
FROM daily_city_weather
WHERE extreme_heat_flag = 1
ORDER BY max_temperature_f DESC;

-- 5. High wind days
SELECT
    weather_date,
    city_name,
    max_wind_speed_mph
FROM daily_city_weather
WHERE high_wind_flag = 1
ORDER BY max_wind_speed_mph DESC;

-- 6. Weather anomalies
SELECT
    weather_date,
    city_name,
    metric_name,
    actual_value,
    expected_value,
    difference_value,
    anomaly_severity
FROM city_weather_anomalies
ORDER BY
    CASE anomaly_severity
        WHEN 'High' THEN 1
        WHEN 'Medium' THEN 2
        ELSE 3
    END,
    ABS(difference_value) DESC;
