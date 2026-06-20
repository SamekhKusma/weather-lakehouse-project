import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.weather_config import (
    BRONZE_DIR,
    SILVER_DIR,
    GOLD_DIR,
    GOLD_DB_PATH,
    EXTREME_COLD_F,
    EXTREME_HEAT_F,
    HEAVY_RAIN_MM,
    HIGH_WIND_MPH,
)


def ensure_dirs() -> None:
    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    GOLD_DIR.mkdir(parents=True, exist_ok=True)


def get_list(container: dict, key: str, fallback_key: str | None = None) -> list:
    if key in container:
        return container[key]
    if fallback_key and fallback_key in container:
        return container[fallback_key]
    return []


def weather_condition(max_temp: float, min_temp: float, rain_mm: float, wind_mph: float) -> str:
    if rain_mm >= HEAVY_RAIN_MM:
        return "Heavy Rain"
    if rain_mm > 0:
        return "Rain"
    if wind_mph >= HIGH_WIND_MPH:
        return "Windy"
    if max_temp >= EXTREME_HEAT_F:
        return "Hot"
    if min_temp <= EXTREME_COLD_F:
        return "Cold"
    return "Clear"


def build_rows_from_bronze() -> tuple[list[dict], list[dict]]:
    daily_rows: list[dict] = []
    hourly_rows: list[dict] = []

    files = sorted(BRONZE_DIR.glob("*_weather_raw.json"))
    if not files:
        raise FileNotFoundError("No Bronze files found. Run scripts/01_ingest_weather.py first.")

    for file_path in files:
        with file_path.open("r", encoding="utf-8") as file:
            payload = json.load(file)

        city_name = payload.get("city_name", "Unknown")
        state_code = payload.get("state_code", "")
        country_code = payload.get("country_code", "")
        source_system = payload.get("source_system", "unknown")
        ingestion_timestamp = payload.get("ingestion_timestamp", datetime.now().isoformat(timespec="seconds"))

        daily = payload.get("daily", {})
        daily_dates = get_list(daily, "time")
        max_temps = get_list(daily, "temperature_2m_max")
        min_temps = get_list(daily, "temperature_2m_min")
        rain_totals = get_list(daily, "precipitation_sum")
        wind_max = get_list(daily, "wind_speed_10m_max", "windspeed_10m_max")

        for i, weather_date in enumerate(daily_dates):
            max_temp = float(max_temps[i]) if i < len(max_temps) and max_temps[i] is not None else None
            min_temp = float(min_temps[i]) if i < len(min_temps) and min_temps[i] is not None else None
            rain_mm = float(rain_totals[i]) if i < len(rain_totals) and rain_totals[i] is not None else 0.0
            wind_mph = float(wind_max[i]) if i < len(wind_max) and wind_max[i] is not None else 0.0

            if max_temp is None or min_temp is None:
                continue

            avg_temp = round((max_temp + min_temp) / 2, 2)
            daily_rows.append(
                {
                    "city_name": city_name,
                    "state_code": state_code,
                    "country_code": country_code,
                    "weather_date": weather_date,
                    "avg_temperature_f": avg_temp,
                    "min_temperature_f": min_temp,
                    "max_temperature_f": max_temp,
                    "precipitation_mm": rain_mm,
                    "max_wind_speed_mph": wind_mph,
                    "dominant_weather_condition": weather_condition(max_temp, min_temp, rain_mm, wind_mph),
                    "extreme_heat_flag": int(max_temp >= EXTREME_HEAT_F),
                    "extreme_cold_flag": int(min_temp <= EXTREME_COLD_F),
                    "heavy_rain_flag": int(rain_mm >= HEAVY_RAIN_MM),
                    "rainy_day_flag": int(rain_mm > 0),
                    "high_wind_flag": int(wind_mph >= HIGH_WIND_MPH),
                    "source_system": source_system,
                    "ingestion_timestamp": ingestion_timestamp,
                }
            )

        hourly = payload.get("hourly", {})
        hourly_times = get_list(hourly, "time")
        hourly_temps = get_list(hourly, "temperature_2m")
        hourly_humidity = get_list(hourly, "relative_humidity_2m")
        hourly_rain = get_list(hourly, "precipitation")
        hourly_wind = get_list(hourly, "wind_speed_10m", "windspeed_10m")

        for i, observation_time in enumerate(hourly_times):
            temp = hourly_temps[i] if i < len(hourly_temps) else None
            humidity = hourly_humidity[i] if i < len(hourly_humidity) else None
            rain = hourly_rain[i] if i < len(hourly_rain) else 0.0
            wind = hourly_wind[i] if i < len(hourly_wind) else 0.0

            hourly_rows.append(
                {
                    "city_name": city_name,
                    "state_code": state_code,
                    "country_code": country_code,
                    "observation_time": observation_time,
                    "observation_date": observation_time[:10],
                    "observation_hour": int(observation_time[11:13]) if len(observation_time) >= 13 else None,
                    "temperature_f": temp,
                    "humidity_pct": humidity,
                    "precipitation_mm": rain,
                    "wind_speed_mph": wind,
                    "source_system": source_system,
                    "ingestion_timestamp": ingestion_timestamp,
                }
            )

    return daily_rows, hourly_rows


def create_anomalies(daily_df: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict] = []
    city_avg = daily_df.groupby("city_name").agg(
        expected_avg_temperature_f=("avg_temperature_f", "mean"),
        expected_precipitation_mm=("precipitation_mm", "mean"),
        expected_wind_speed_mph=("max_wind_speed_mph", "mean"),
    ).reset_index()

    merged = daily_df.merge(city_avg, on="city_name", how="left")

    for _, row in merged.iterrows():
        checks = [
            ("Temperature", float(row["avg_temperature_f"]), float(row["expected_avg_temperature_f"]), 8, 14),
            ("Rainfall", float(row["precipitation_mm"]), float(row["expected_precipitation_mm"]), 8, 16),
            ("Wind", float(row["max_wind_speed_mph"]), float(row["expected_wind_speed_mph"]), 6, 12),
        ]
        for metric_name, actual, expected, medium_threshold, high_threshold in checks:
            difference = round(actual - expected, 2)
            abs_diff = abs(difference)
            if abs_diff >= high_threshold:
                severity = "High"
            elif abs_diff >= medium_threshold:
                severity = "Medium"
            else:
                continue

            rows.append(
                {
                    "city_name": row["city_name"],
                    "state_code": row["state_code"],
                    "country_code": row["country_code"],
                    "weather_date": row["weather_date"],
                    "metric_name": metric_name,
                    "actual_value": round(actual, 2),
                    "expected_value": round(expected, 2),
                    "difference_value": difference,
                    "anomaly_type": metric_name,
                    "anomaly_severity": severity,
                }
            )

    return pd.DataFrame(rows)


def write_outputs(daily_df: pd.DataFrame, hourly_df: pd.DataFrame, anomaly_df: pd.DataFrame) -> None:
    daily_df.to_csv(SILVER_DIR / "daily_weather_clean.csv", index=False)
    hourly_df.to_csv(SILVER_DIR / "hourly_weather_clean.csv", index=False)

    city_summary_df = daily_df.groupby(["city_name", "state_code", "country_code"], as_index=False).agg(
        avg_temperature_f=("avg_temperature_f", "mean"),
        hottest_temperature_f=("max_temperature_f", "max"),
        coldest_temperature_f=("min_temperature_f", "min"),
        total_precipitation_mm=("precipitation_mm", "sum"),
        avg_wind_speed_mph=("max_wind_speed_mph", "mean"),
        extreme_heat_days=("extreme_heat_flag", "sum"),
        extreme_cold_days=("extreme_cold_flag", "sum"),
        rainy_days=("rainy_day_flag", "sum"),
        heavy_rain_days=("heavy_rain_flag", "sum"),
        high_wind_days=("high_wind_flag", "sum"),
    )

    city_summary_df["avg_temperature_f"] = city_summary_df["avg_temperature_f"].round(2)
    city_summary_df["total_precipitation_mm"] = city_summary_df["total_precipitation_mm"].round(2)
    city_summary_df["avg_wind_speed_mph"] = city_summary_df["avg_wind_speed_mph"].round(2)

    if GOLD_DB_PATH.exists():
        GOLD_DB_PATH.unlink()

    with sqlite3.connect(GOLD_DB_PATH) as con:
        daily_df.to_sql("daily_city_weather", con, index=False, if_exists="replace")
        hourly_df.to_sql("hourly_weather_observations", con, index=False, if_exists="replace")
        city_summary_df.to_sql("city_weather_summary", con, index=False, if_exists="replace")
        anomaly_df.to_sql("city_weather_anomalies", con, index=False, if_exists="replace")

        con.execute("CREATE INDEX IF NOT EXISTS idx_daily_city_date ON daily_city_weather(city_name, weather_date)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_hourly_city_time ON hourly_weather_observations(city_name, observation_time)")
        con.execute("CREATE INDEX IF NOT EXISTS idx_anomaly_city_date ON city_weather_anomalies(city_name, weather_date)")


def main() -> None:
    ensure_dirs()
    daily_rows, hourly_rows = build_rows_from_bronze()

    daily_df = pd.DataFrame(daily_rows).sort_values(["weather_date", "city_name"])
    hourly_df = pd.DataFrame(hourly_rows).sort_values(["observation_time", "city_name"])
    anomaly_df = create_anomalies(daily_df)

    write_outputs(daily_df, hourly_df, anomaly_df)

    print("Silver CSV files created:")
    print(f"  {SILVER_DIR / 'daily_weather_clean.csv'}")
    print(f"  {SILVER_DIR / 'hourly_weather_clean.csv'}")
    print("Gold SQLite database created:")
    print(f"  {GOLD_DB_PATH}")
    print("Gold tables:")
    print("  daily_city_weather")
    print("  hourly_weather_observations")
    print("  city_weather_summary")
    print("  city_weather_anomalies")


if __name__ == "__main__":
    main()
