# Weather Data Lakehouse Project

This is a complete local Weather Data Lakehouse project using Python, SQLite, Pandas, Plotly, and Streamlit.

It follows a simple medallion architecture:

```text
Weather API or sample generator
        ↓
Bronze layer: raw JSON files
        ↓
Silver layer: cleaned CSV files
        ↓
Gold layer: SQLite analytics tables
        ↓
Streamlit dashboard
```

## What this project does

The project analyzes weather data for:

- Bentonville
- Dallas
- Phoenix
- Seattle
- Chicago

It shows:

- Average temperature by city
- Daily temperature trends
- Rainfall trends
- Extreme heat days
- Extreme cold days
- Wind patterns
- Weather anomalies
- SQL-ready Gold analytics tables

## Folder structure

```text
weather-lakehouse-project/
│
├── app.py
├── run_pipeline.py
├── requirements.txt
├── README.md
│
├── scripts/
│   ├── 01_ingest_weather.py
│   ├── 02_transform_weather.py
│   └── 03_query_examples.py
│
├── src/
│   ├── __init__.py
│   └── weather_config.py
│
├── sql/
│   └── analytics_queries.sql
│
└── data/
    ├── bronze/
    ├── silver/
    └── gold/
```

## Quick start

### 1. Open terminal inside the project folder

```bash
cd weather-lakehouse-project
```

### 2. Create a virtual environment

Windows:

```bash
python -m venv .venv
.venv\Scripts\activate
```

Mac or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the pipeline

This uses sample weather data, so it works even without an API key.

```bash
python run_pipeline.py
```

This creates:

```text
data/bronze/*.json
data/silver/daily_weather_clean.csv
data/silver/hourly_weather_clean.csv
data/gold/weather_lakehouse.sqlite
```

### 5. Start the dashboard

```bash
streamlit run app.py
```

Then open the local URL shown in your terminal, usually:

```text
http://localhost:8501
```

## Use live weather data

This project can also pull live forecast data from Open-Meteo.

Run:

```bash
python run_pipeline.py --live
```

No API key is required.

If the live API call fails, the script falls back to sample data.

## Run SQL examples

```bash
python scripts/03_query_examples.py
```

Example questions answered by SQL:

```text
Which city has the highest average temperature?
Which city had the most rainfall?
Which days had extreme heat?
What is the latest available weather date?
Show weather anomalies.
```

## Gold tables

The SQLite database is here:

```text
data/gold/weather_lakehouse.sqlite
```

It contains these tables:

```text
daily_city_weather
hourly_weather_observations
city_weather_summary
city_weather_anomalies
```

## Project explanation for class or resume

This project is a Weather Data Lakehouse built using Python, SQLite, Pandas, and Streamlit. It follows the medallion architecture pattern with Bronze, Silver, and Gold layers. Raw weather data is stored as JSON in the Bronze layer. Cleaned weather observations are stored as CSV files in the Silver layer. Analytics-ready tables are stored in SQLite in the Gold layer. A Streamlit dashboard visualizes temperature, rainfall, wind speed, and extreme weather patterns across multiple cities.

## Resume line

Built a Weather Data Lakehouse using Python, SQLite, Pandas, and Streamlit, implementing Bronze, Silver, and Gold layers to ingest weather data, transform it into analytics-ready tables, and visualize city-level weather trends.

## GitHub upload

```bash
git init
git add .
git commit -m "Initial weather lakehouse project"
git branch -M main
git remote add origin YOUR_GITHUB_REPO_URL
git push -u origin main
```
