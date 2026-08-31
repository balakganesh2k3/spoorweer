"""
Ingest the full KNMI daily weather observations archive into bronze.

Unlike NS disruptions (fetched per-day), this KNMI dataset publishes ONE
file containing the FULL historical archive (1951-present, 49 stations,
confirmed via inspect_knmi_file.py) that grows by ~1 day each time KNMI
updates it. There is no per-date file to fetch — "today's pull" means
re-downloading the whole archive, which happens to include today's row.

Run:
    python -m ingestion.ingest_weather

Partitioning: bronze is partitioned by INGESTION run date (when we pulled
it), not observation date, since one pull contains ~75 years of dates at
once. Re-running on different days produces overlapping history across
partitions — expected, and handled by silver_weather.sql's dedup, same
pattern as silver_disruptions.sql.
"""

from __future__ import annotations

import os
from datetime import date

from dotenv import load_dotenv

from ingestion.bronze_writer import get_bronze_writer
from ingestion.knmi_api_client import KNMIApiClient

DATASET_NAME = "etmaalgegevensKNMIstations"
DATASET_VERSION = "1"
# Confirmed via inspect_knmi.py — this dataset currently publishes exactly
# one file containing the full archive, not per-date files.
FILENAME = "KIS___OPER_P___OBS_____L2.nc"


def ingest_full_archive() -> None:
    load_dotenv()
    client = KNMIApiClient()
    writer = get_bronze_writer(os.environ.get("BRONZE_DATA_DIR", "./data/bronze"))

    download_url = client.get_download_url(DATASET_NAME, DATASET_VERSION, FILENAME)
    content = client.download_file(download_url)

    record = {
        "filename": FILENAME,
        "size_bytes": len(content),
        # Latin-1 round trip: every byte 0-255 maps to a unique latin-1
        # code point, so this losslessly carries raw NetCDF binary content
        # inside a JSON string. parse_knmi_netcdf.py reverses it with
        # .encode("latin-1") to recover the exact original bytes.
        "content": content.decode("latin-1"),
    }

    writer.write(
        source="knmi_weather",
        partition_date=date.today(),
        records=[record],
        metadata={"dataset": DATASET_NAME, "version": DATASET_VERSION,
                  "note": "full archive pull, not date-filtered"},
    )
    print(f"wrote KNMI archive snapshot ({len(content)} bytes) for pull date {date.today().isoformat()}")


if __name__ == "__main__":
    ingest_full_archive()