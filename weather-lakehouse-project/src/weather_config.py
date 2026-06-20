from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
GOLD_DIR = DATA_DIR / "gold"
GOLD_DB_PATH = GOLD_DIR / "weather_lakehouse.sqlite"

CITY_COORDINATES = {
    "Bentonville": {"lat": 36.3729, "lon": -94.2088, "state": "AR", "country": "US"},
    "Dallas": {"lat": 32.7767, "lon": -96.7970, "state": "TX", "country": "US"},
    "Phoenix": {"lat": 33.4484, "lon": -112.0740, "state": "AZ", "country": "US"},
    "Seattle": {"lat": 47.6062, "lon": -122.3321, "state": "WA", "country": "US"},
    "Chicago": {"lat": 41.8781, "lon": -87.6298, "state": "IL", "country": "US"},
}

EXTREME_HEAT_F = 95
EXTREME_COLD_F = 32
HEAVY_RAIN_MM = 25
HIGH_WIND_MPH = 30
