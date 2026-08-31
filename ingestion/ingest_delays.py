"""
Ingest NS departures for a set of stations into the bronze layer.

Run for a specific day (defaults to today):
    python -m ingestion.ingest_delays --date 2026-08-17

Design notes:
- One partition per (station, date). Rerunning for the same date overwrites
  that partition rather than duplicating it (see bronze_writer.py for why).
- Station list lives here as a simple constant for now. Once this is real
  infra, this becomes a config file or a dbt seed, not something buried in
  ingestion code.

IMPORTANT CAVEAT — read before scheduling this: the NS `/departures`
endpoint returns a *live snapshot* (what's departing soon), not a queryable
history for an arbitrary past date. There is no "give me all of 2026-08-17's
departures" call. That means the --date flag here is really only meaningful
for organizing where snapshots land, not for backfilling history you don't
already have.

The correct production shape is: run this script every N minutes throughout
the day via a scheduler, and each run's snapshot gets appended into that
day's partition (not overwritten) using a timestamped sub-key, while still
being idempotent per exact snapshot timestamp. The current single-write-per-
partition version below is a simplified first pass to get the pipeline
working end-to-end — flagging this now so it isn't mistaken for the final
design once we build the real scheduling logic.
"""

from __future__ import annotations

import argparse
import os
from datetime import date, datetime

from dotenv import load_dotenv

from ingestion.bronze_writer import get_bronze_writer
from ingestion.ns_api_client import NSApiClient

# Start small and deliberately: a handful of major stations is enough to
# prove the pipeline works end-to-end before scaling out to the full network.
STATIONS = ["ASD", "UT", "RTD", "GVC", "EHV"]  # Amsterdam C, Utrecht C, Rotterdam C, Den Haag C, Eindhoven


def ingest_day(target_date: date) -> None:
    load_dotenv()
    client = NSApiClient()
    writer = get_bronze_writer(os.environ.get("BRONZE_DATA_DIR", "./data/bronze"))

    for station in STATIONS:
        departures = client.get_departures(station)
        path = writer.write(
            source=f"ns_departures_{station}",
            partition_date=target_date,
            records=departures,
            metadata={"station_code": station, "api": "ns_reisinformatie_v2_departures"},
        )
        print(f"[{station}] wrote {len(departures)} departure records -> {path}")

    disruptions = client.get_disruptions()
    writer.write(
      source="ns_disruptions",
      partition_date=date.today(),
      records=disruptions if isinstance(disruptions, list) else [disruptions],
      metadata={"api": "ns_reisinformatie_v3_disruptions"},
    )
    print(f"wrote disruptions snapshot for pull date {date.today().isoformat()}")

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Ingest NS delay data into bronze.")
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="Date to ingest, YYYY-MM-DD. Defaults to today (UTC).",
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = _parse_args()
    target = datetime.strptime(args.date, "%Y-%m-%d").date() if args.date else date.today()
    ingest_day(target)
