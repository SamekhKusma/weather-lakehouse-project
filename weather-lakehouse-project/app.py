import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from src.weather_config import GOLD_DB_PATH

st.set_page_config(page_title="Weather Lakehouse Dashboard", layout="wide")

st.title("Weather Data Lakehouse Dashboard")
st.caption("Bronze raw JSON → Silver clean CSV → Gold SQLite analytics tables")


def read_table(table_name: str) -> pd.DataFrame:
    if not GOLD_DB_PATH.exists():
        st.error("Gold database was not found. Run: python run_pipeline.py")
        st.stop()
    with sqlite3.connect(GOLD_DB_PATH) as con:
        return pd.read_sql_query(f"SELECT * FROM {table_name}", con)


@st.cache_data
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    daily = read_table("daily_city_weather")
    summary = read_table("city_weather_summary")
    anomalies = read_table("city_weather_anomalies")
    daily["weather_date"] = pd.to_datetime(daily["weather_date"])
    if not anomalies.empty:
        anomalies["weather_date"] = pd.to_datetime(anomalies["weather_date"])
    return daily, summary, anomalies


def answer_question(question: str, daily: pd.DataFrame, summary: pd.DataFrame, anomalies: pd.DataFrame) -> tuple[str, pd.DataFrame | None]:
    normalized = question.lower().strip()

    if "highest average" in normalized or "hottest city" in normalized:
        result = summary.sort_values("avg_temperature_f", ascending=False).head(1)
        city = result.iloc[0]["city_name"]
        temp = result.iloc[0]["avg_temperature_f"]
        return f"{city} has the highest average temperature at {temp:.1f} F.", result

    if "most rainfall" in normalized or "rainiest" in normalized:
        result = summary.sort_values("total_precipitation_mm", ascending=False).head(1)
        city = result.iloc[0]["city_name"]
        rain = result.iloc[0]["total_precipitation_mm"]
        return f"{city} has the most rainfall at {rain:.1f} mm.", result

    if "extreme heat" in normalized:
        result = daily[daily["extreme_heat_flag"] == 1].sort_values("max_temperature_f", ascending=False)
        if result.empty:
            return "There are no extreme heat days in the current data.", result
        return f"There are {len(result)} extreme heat day records.", result[["weather_date", "city_name", "max_temperature_f"]]

    if "anomal" in normalized or "unusual" in normalized:
        if anomalies.empty:
            return "No weather anomalies were detected in the current data.", anomalies
        result = anomalies.sort_values(["anomaly_severity", "difference_value"], ascending=[True, False])
        return f"There are {len(result)} anomaly records in the current data.", result

    if "latest" in normalized:
        latest_date = daily["weather_date"].max().date()
        return f"The latest available weather date is {latest_date}.", None

    return (
        "Try one of these: highest average temperature, most rainfall, extreme heat days, latest weather date, or weather anomalies.",
        None,
    )


daily_df, summary_df, anomalies_df = load_data()

min_date = daily_df["weather_date"].min().date()
max_date = daily_df["weather_date"].max().date()

st.sidebar.header("Filters")
selected_cities = st.sidebar.multiselect(
    "Cities",
    sorted(daily_df["city_name"].unique()),
    default=sorted(daily_df["city_name"].unique()),
)

date_range = st.sidebar.date_input(
    "Date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

filtered = daily_df[daily_df["city_name"].isin(selected_cities)].copy()
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = date_range
    filtered = filtered[
        (filtered["weather_date"].dt.date >= start_date)
        & (filtered["weather_date"].dt.date <= end_date)
    ]

if filtered.empty:
    st.warning("No records match the selected filters.")
    st.stop()

metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
metric_col1.metric("Cities", filtered["city_name"].nunique())
metric_col2.metric("Avg Temp F", f"{filtered['avg_temperature_f'].mean():.1f}")
metric_col3.metric("Total Rain mm", f"{filtered['precipitation_mm'].sum():.1f}")
metric_col4.metric("Extreme Heat Records", int(filtered["extreme_heat_flag"].sum()))

st.subheader("Temperature Trend")
fig_temp = px.line(
    filtered,
    x="weather_date",
    y="avg_temperature_f",
    color="city_name",
    markers=True,
    title="Average Daily Temperature by City",
)
st.plotly_chart(fig_temp, use_container_width=True)

st.subheader("Rainfall by Day")
fig_rain = px.bar(
    filtered,
    x="weather_date",
    y="precipitation_mm",
    color="city_name",
    barmode="group",
    title="Daily Precipitation by City",
)
st.plotly_chart(fig_rain, use_container_width=True)

st.subheader("City Comparison")
filtered_summary = summary_df[summary_df["city_name"].isin(selected_cities)]
fig_summary = px.bar(
    filtered_summary,
    x="city_name",
    y="avg_temperature_f",
    title="Average Temperature by City",
)
st.plotly_chart(fig_summary, use_container_width=True)

st.subheader("Ask Simple Analyst Questions")
question = st.selectbox(
    "Choose a question",
    [
        "Which city has the highest average temperature?",
        "Which city had the most rainfall?",
        "Which days had extreme heat?",
        "What is the latest weather date?",
        "Show weather anomalies.",
    ],
)
answer, result_df = answer_question(question, daily_df, summary_df, anomalies_df)
st.write(answer)
if result_df is not None:
    st.dataframe(result_df, use_container_width=True)

st.subheader("Gold Table: Daily City Weather")
st.dataframe(filtered.sort_values(["weather_date", "city_name"]), use_container_width=True)

st.subheader("Gold Table: City Weather Summary")
st.dataframe(filtered_summary.sort_values("avg_temperature_f", ascending=False), use_container_width=True)

st.subheader("SQL Examples")
st.code(
    """
SELECT city_name, AVG(avg_temperature_f) AS avg_temperature_f
FROM daily_city_weather
GROUP BY city_name
ORDER BY avg_temperature_f DESC;

SELECT city_name, SUM(precipitation_mm) AS total_precipitation_mm
FROM daily_city_weather
GROUP BY city_name
ORDER BY total_precipitation_mm DESC;
    """,
    language="sql",
)
