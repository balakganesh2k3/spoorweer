"""
Parses the raw KNMI NetCDF bronze archive into a tidy per-(station, date)
table and writes it to a pre_silver parquet file dbt can read directly.
DuckDB can't parse NetCDF itself, so this step exists outside dbt.

Variable mapping and units below are CONFIRMED against a real downloaded
file (see inspect_knmi_file.py / check_knmi_units.py output) — already in
real-world units, no scaling applied.

Run:
    python -m ingestion.parse_knmi_netcdf --pull-date 2026-08-20
"""

from __future__ import annotations

import argparse
import io
import json
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import xarray as xr

VARIABLE_MAP = {
    "TG": "avg_temp_c",
    "RH": "precipitation_mm",
    "DDVEC": "wind_direction_deg",
    "FHVEC": "wind_speed_ms",
    "UG": "relative_humidity_pct",
    "EV24": "evapotranspiration_mm",
    "PG": "pressure_hpa",
}


def parse_bronze_file(bronze_json_path: Path) -> pd.DataFrame:
    with open(bronze_json_path, encoding="utf-8") as f:
        bronze = json.load(f)

    record = bronze["records"][0]  # one archive file per pull
    raw_bytes = record["content"].encode("latin-1")

    with xr.open_dataset(io.BytesIO(raw_bytes), engine="h5netcdf") as ds:
        df = ds[list(VARIABLE_MAP.keys())].to_dataframe().reset_index()

    df = df.rename(columns=VARIABLE_MAP)
    df["observation_date"] = pd.to_datetime(df["time"]).dt.date
    df["ingested_at"] = bronze["ingested_at"]

    keep = ["station", "observation_date", "ingested_at"] + list(VARIABLE_MAP.values())
    return df[keep]


def parse_pull(pull_date: date, bronze_dir: str = "./data/bronze",
               output_dir: str = "./data/pre_silver") -> None:
    bronze_path = Path(bronze_dir) / "knmi_weather" / f"dt={pull_date.isoformat()}" / "data.json"
    if not bronze_path.exists():
        print(f"No bronze file at {bronze_path} — run ingest_weather.py first.")
        return

    df = parse_bronze_file(bronze_path)

    out_path = Path(output_dir) / "knmi_weather" / f"dt={pull_date.isoformat()}"
    out_path.mkdir(parents=True, exist_ok=True)
    df.to_parquet(out_path / "weather.parquet", index=False)
    print(f"wrote {len(df)} row(s) ({df['station'].nunique()} stations x "
          f"{df['observation_date'].nunique()} dates) to {out_path / 'weather.parquet'}")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Parse a bronze KNMI archive pull into pre_silver parquet.")
    parser.add_argument("--pull-date", type=str, required=True, help="YYYY-MM-DD, the bronze partition_date to parse")
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    target = datetime.strptime(args.pull_date, "%Y-%m-%d").date()
    parse_pull(target)