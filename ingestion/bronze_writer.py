"""
Idempotent writer for the bronze layer.

Why this exists (don't skip this comment, it's the whole point of the file):
Scheduled ingestion jobs WILL fail and get rerun — by a scheduler retry, by you
manually rerunning a failed day, by a backfill. If a rerun just appends data,
you silently duplicate a day's records and every downstream aggregate is wrong
in a way that's hard to notice (numbers are just "a bit off", not obviously broken).

The fix: partition bronze data by (source, date), and make writing a given
partition an overwrite, not an append. Rerunning ingestion for 2026-08-15
should always produce exactly one copy of 2026-08-15's data, no matter how
many times it runs.
"""

from __future__ import annotations

import json
import os
from datetime import date
from pathlib import Path
from typing import Any


class BronzeWriter:
    """Writes raw API responses to a partitioned, idempotent local bronze store.

    Layout: {base_dir}/{source}/dt={YYYY-MM-DD}/data.json

    This mirrors how you'd partition in Azure Data Lake / Blob Storage later —
    the local filesystem layout is deliberately the same shape as the eventual
    cloud layout, so migrating the write target is a small change, not a redesign.
    """

    def __init__(self, base_dir: str | Path):
        self.base_dir = Path(base_dir)

    def _partition_path(self, source: str, partition_date: date) -> Path:
        return self.base_dir / source / f"dt={partition_date.isoformat()}"

    def write(self, source: str, partition_date: date, records: list[dict[str, Any]],
              metadata: dict[str, Any] | None = None) -> Path:
        """Overwrite the partition for (source, partition_date) with `records`.

        Overwrite, not append — this is what makes reruns safe. If this partition
        was already ingested (e.g. a scheduler retry, or you rerunning a failed
        day by hand), this call produces the same end state either way.
        """
        partition_dir = self._partition_path(source, partition_date)
        partition_dir.mkdir(parents=True, exist_ok=True)

        payload = {
            "source": source,
            "partition_date": partition_date.isoformat(),
            "record_count": len(records),
            "ingested_at": _utc_now_iso(),
            "metadata": metadata or {},
            "records": records,
        }

        out_path = partition_dir / "data.json"
        tmp_path = partition_dir / "data.json.tmp"

        # Write to a temp file then atomically rename. If the process dies
        # mid-write, you never end up with a half-written data.json — you
        # either have the old complete file or the new complete file, never
        # a corrupt partial one.
        with open(tmp_path, "w") as f:
            json.dump(payload, f, indent=2)
        os.replace(tmp_path, out_path)

        return out_path

    def exists(self, source: str, partition_date: date) -> bool:
        return self._partition_path(source, partition_date).joinpath("data.json").exists()

    def read(self, source: str, partition_date: date) -> dict[str, Any]:
        path = self._partition_path(source, partition_date) / "data.json"
        with open(path) as f:
            return json.load(f)


def _utc_now_iso() -> str:
    from datetime import datetime, timezone
    return datetime.now(timezone.utc).isoformat()

class AzureBronzeWriter:
    """Same interface as BronzeWriter, writing to ADLS Gen2 instead of local
    disk. Same partition layout — {source}/dt={date}/data.json — so nothing
    downstream needs to know which backend wrote the data.

    NOTE: unlike BronzeWriter's tmp-file+atomic-rename pattern, this relies
    on ADLS Gen2's overwrite_data() being a single upload call — not the same
    crash-safety guarantee as the local version, but acceptable for this
    project's scope. Documented here rather than silently assumed equivalent.
    """

    def __init__(self, filesystem: str = "bronze"):
        from azure.storage.filedatalake import DataLakeServiceClient

        conn_str = os.environ["AZURE_STORAGE_CONNECTION_STRING"]
        service_client = DataLakeServiceClient.from_connection_string(conn_str)
        self.filesystem_client = service_client.get_file_system_client(filesystem)

    def _partition_path(self, source: str, partition_date: date) -> str:
        return f"{source}/dt={partition_date.isoformat()}/data.json"

    def write(self, source: str, partition_date: date, records: list[dict[str, Any]],
              metadata: dict[str, Any] | None = None) -> str:
        path = self._partition_path(source, partition_date)
        payload = {
            "source": source,
            "partition_date": partition_date.isoformat(),
            "record_count": len(records),
            "ingested_at": _utc_now_iso(),
            "metadata": metadata or {},
            "records": records,
        }
        data = json.dumps(payload, indent=2).encode("utf-8")

        file_client = self.filesystem_client.get_file_client(path)
        file_client.upload_data(data, overwrite=True)
        return path

    def exists(self, source: str, partition_date: date) -> bool:
        from azure.core.exceptions import ResourceNotFoundError

        file_client = self.filesystem_client.get_file_client(
            self._partition_path(source, partition_date)
        )
        try:
            file_client.get_file_properties()
            return True
        except ResourceNotFoundError:
            return False

    def read(self, source: str, partition_date: date) -> dict[str, Any]:
        file_client = self.filesystem_client.get_file_client(
            self._partition_path(source, partition_date)
        )
        download = file_client.download_file()
        return json.loads(download.readall())


def get_bronze_writer(base_dir: str | Path | None = None):
    """Picks the write backend via BRONZE_STORAGE_BACKEND env var — defaults
    to local so day-to-day dev never needs Azure credentials. Set to "azure"
    explicitly to write real data to ADLS Gen2 instead.
    """
    backend = os.environ.get("BRONZE_STORAGE_BACKEND", "local").lower()
    if backend == "azure":
        return AzureBronzeWriter()
    return BronzeWriter(base_dir or os.environ.get("BRONZE_DATA_DIR", "./data/bronze"))