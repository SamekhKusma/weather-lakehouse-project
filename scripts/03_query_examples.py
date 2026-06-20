import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))

from src.weather_config import GOLD_DB_PATH

QUERIES = {
    "Latest available weather date": """
        SELECT MAX(weather_date) AS latest_weather_date
        FROM daily_city_weather;
    """,
    "Average temperature by city": """
        SELECT city_name, ROUND(AVG(avg_temperature_f), 2) AS avg_temperature_f
        FROM daily_city_weather
        GROUP BY city_name
        ORDER BY avg_temperature_f DESC;
    """,
    "Rainiest city": """
        SELECT city_name, ROUND(SUM(precipitation_mm), 2) AS total_precipitation_mm
        FROM daily_city_weather
        GROUP BY city_name
        ORDER BY total_precipitation_mm DESC
        LIMIT 1;
    """,
    "Extreme heat days": """
        SELECT weather_date, city_name, max_temperature_f
        FROM daily_city_weather
        WHERE extreme_heat_flag = 1
        ORDER BY max_temperature_f DESC;
    """,
    "Weather anomalies": """
        SELECT weather_date, city_name, metric_name, actual_value, expected_value, difference_value, anomaly_severity
        FROM city_weather_anomalies
        ORDER BY CASE anomaly_severity WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END,
                 ABS(difference_value) DESC;
    """,
}


def print_rows(title: str, columns: list[str], rows: list[tuple]) -> None:
    print("\n" + title)
    print("=" * len(title))
    print(" | ".join(columns))
    print("-" * 80)
    for row in rows:
        print(" | ".join(str(value) for value in row))


def main() -> None:
    if not GOLD_DB_PATH.exists():
        raise FileNotFoundError("Gold database not found. Run python run_pipeline.py first.")

    with sqlite3.connect(GOLD_DB_PATH) as con:
        for title, query in QUERIES.items():
            cursor = con.execute(query)
            columns = [description[0] for description in cursor.description]
            rows = cursor.fetchall()
            print_rows(title, columns, rows)


if __name__ == "__main__":
    main()
