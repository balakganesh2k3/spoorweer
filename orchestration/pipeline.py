"""
Runs the full pipeline for one day: ingest bronze -> dbt build (run + test).

This is a placeholder for real orchestration (Azure Data Factory, Dagster,
or even just a cron-triggered Azure Function) — it exists now so the
end-to-end flow can be exercised locally with one command, before we decide
what actually schedules it in the cloud.

Run:
    python -m orchestration.pipeline --date 2026-08-17
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import date, datetime

from ingestion.ingest_delays import ingest_day as ingest_delays
from ingestion.ingest_weather import ingest_day as ingest_weather


def run_pipeline(target_date: date) -> None:
    print(f"=== Ingesting bronze data for {target_date} ===")
    ingest_delays(target_date)
    ingest_weather(target_date)

    print("=== Running dbt build (run + test) ===")
    result = subprocess.run(
       ["dbt", "build", "--target", "dev"],
       cwd="dbt_project",
       check=True,
    )
    if result.returncode != 0:
        print("dbt build failed — see output above.", file=sys.stderr)
        sys.exit(result.returncode)

    print("=== Pipeline complete ===")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the full ingest -> dbt pipeline for one day.")
    parser.add_argument("--date", type=str, default=None, help="YYYY-MM-DD, defaults to today (UTC).")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    target = datetime.strptime(args.date, "%Y-%m-%d").date() if args.date else date.today()
    run_pipeline(target)
