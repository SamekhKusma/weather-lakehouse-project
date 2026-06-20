import argparse
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent


def run_step(command: list[str]) -> None:
    print("\nRunning:", " ".join(command))
    subprocess.run(command, cwd=PROJECT_ROOT, check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the full weather lakehouse pipeline.")
    parser.add_argument(
        "--live",
        action="store_true",
        help="Use live Open-Meteo API data. Default uses included sample data pattern.",
    )
    args = parser.parse_args()

    ingest_command = [sys.executable, "scripts/01_ingest_weather.py"]
    if args.live:
        ingest_command.append("--live")

    run_step(ingest_command)
    run_step([sys.executable, "scripts/02_transform_weather.py"])
    run_step([sys.executable, "scripts/03_query_examples.py"])

    print("\nPipeline completed successfully.")
    print("Start the dashboard with:")
    print("  streamlit run app.py")


if __name__ == "__main__":
    main()
