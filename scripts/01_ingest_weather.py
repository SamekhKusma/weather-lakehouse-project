import argparse
import json
import math
import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.weather_config import BRONZE_DIR, CITY_COORDINATES


def ensure_dirs() -> None:
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)


def build_open_meteo_url(lat: float, lon: float) -> str:
    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max",
        "hourly": "temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m",
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
        "precipitation_unit": "mm",
        "timezone": "auto",
        "forecast_days": 7,
    }
    return "https://api.open-meteo.com/v1/forecast?" + urlencode(params)


def fetch_live_weather(city_name: str, city_info: dict) -> dict:
    try:
        import requests
    except ImportError as exc:
        raise RuntimeError("The requests package is required for live API ingestion.") from exc

    url = build_open_meteo_url(city_info["lat"], city_info["lon"])
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    payload = response.json()
    payload["source_system"] = "open-meteo"
    payload["city_name"] = city_name
    payload["state_code"] = city_info["state"]
    payload["country_code"] = city_info["country"]
    payload["latitude"] = city_info["lat"]
    payload["longitude"] = city_info["lon"]
    payload["ingestion_timestamp"] = datetime.now().isoformat(timespec="seconds")
    return payload


def generate_sample_weather(city_name: str, city_info: dict, days: int = 7) -> dict:
    random.seed(city_name)

    today = date.today()
    base_profiles = {
        "Bentonville": {"high": 86, "low": 67, "humidity": 66, "rain_chance": 0.35, "wind": 9},
        "Dallas": {"high": 94, "low": 75, "humidity": 58, "rain_chance": 0.20, "wind": 12},
        "Phoenix": {"high": 106, "low": 82, "humidity": 23, "rain_chance": 0.05, "wind": 10},
        "Seattle": {"high": 69, "low": 55, "humidity": 78, "rain_chance": 0.55, "wind": 7},
        "Chicago": {"high": 80, "low": 63, "humidity": 64, "rain_chance": 0.30, "wind": 14},
    }
    profile = base_profiles.get(city_name, base_profiles["Bentonville"])

    daily_time = []
    daily_max = []
    daily_min = []
    daily_rain = []
    daily_wind_max = []

    hourly_time = []
    hourly_temp = []
    hourly_humidity = []
    hourly_rain = []
    hourly_wind = []

    for day_index in range(days):
        current_day = today + timedelta(days=day_index)
        seasonal_shift = math.sin(day_index / 2.0) * 3
        high = round(profile["high"] + seasonal_shift + random.uniform(-4, 4), 1)
        low = round(profile["low"] + seasonal_shift + random.uniform(-3, 3), 1)
        rain_happened = random.random() < profile["rain_chance"]
        rain_total = round(random.uniform(1, 18), 1) if rain_happened else 0.0
        wind_peak = round(profile["wind"] + random.uniform(2, 12), 1)

        daily_time.append(current_day.isoformat())
        daily_max.append(high)
        daily_min.append(low)
        daily_rain.append(rain_total)
        daily_wind_max.append(wind_peak)

        for hour in range(24):
            timestamp = datetime.combine(current_day, datetime.min.time()) + timedelta(hours=hour)
            day_curve = math.sin((hour - 6) / 24 * 2 * math.pi)
            temp = round(((high + low) / 2) + day_curve * ((high - low) / 2) + random.uniform(-1.2, 1.2), 1)
            humidity = max(10, min(100, round(profile["humidity"] - day_curve * 12 + random.uniform(-6, 6), 0)))
            rain_amount = 0.0
            if rain_happened and hour in random.sample(range(24), k=4):
                rain_amount = round(rain_total / 4 + random.uniform(0, 1.5), 1)
            wind_speed = round(max(0, profile["wind"] + random.uniform(-3, 6)), 1)

            hourly_time.append(timestamp.strftime("%Y-%m-%dT%H:%M"))
            hourly_temp.append(temp)
            hourly_humidity.append(humidity)
            hourly_rain.append(rain_amount)
            hourly_wind.append(wind_speed)

    return {
        "source_system": "sample_generator",
        "city_name": city_name,
        "state_code": city_info["state"],
        "country_code": city_info["country"],
        "latitude": city_info["lat"],
        "longitude": city_info["lon"],
        "ingestion_timestamp": datetime.now().isoformat(timespec="seconds"),
        "daily": {
            "time": daily_time,
            "temperature_2m_max": daily_max,
            "temperature_2m_min": daily_min,
            "precipitation_sum": daily_rain,
            "wind_speed_10m_max": daily_wind_max,
        },
        "hourly": {
            "time": hourly_time,
            "temperature_2m": hourly_temp,
            "relative_humidity_2m": hourly_humidity,
            "precipitation": hourly_rain,
            "wind_speed_10m": hourly_wind,
        },
    }


def save_payload(city_name: str, payload: dict) -> Path:
    safe_city = city_name.lower().replace(" ", "_")
    output_path = BRONZE_DIR / f"{safe_city}_weather_raw.json"
    with output_path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2)
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest weather data into the Bronze layer.")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Fetch live forecast data from Open-Meteo. Default uses deterministic sample data.",
    )
    args = parser.parse_args()

    ensure_dirs()

    for city_name, city_info in CITY_COORDINATES.items():
        if args.live:
            try:
                payload = fetch_live_weather(city_name, city_info)
            except Exception as exc:
                print(f"Live fetch failed for {city_name}. Using sample data instead. Error: {exc}")
                payload = generate_sample_weather(city_name, city_info)
        else:
            payload = generate_sample_weather(city_name, city_info)

        output_path = save_payload(city_name, payload)
        print(f"Bronze saved: {output_path}")


if __name__ == "__main__":
    main()
