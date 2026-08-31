"""
Thin client for the KNMI Data Platform Open Data API.

Worth understanding before you use this: KNMI's Open Data API is NOT a
simple "give me JSON for a date" REST API like NS's. It's a *file* API —
each dataset (e.g. daily station observations) is published as a series of
files (often NetCDF, sometimes CSV/txt), and the API's job is to list which
files exist and hand you a short-lived download URL for each one. So
ingestion here is a two-step dance: (1) list files for the dataset/date,
(2) fetch the download URL for each file, (3) download it.

This matters for the bronze layer: bronze here should store the raw
downloaded file bytes/content, not a JSON reshaping of it — parsing NetCDF
into rows is silver-layer work.

Auth: raw API key in the `Authorization` header (NOT "Bearer <key>" —
just the key itself, per KNMI's docs).

NOTE: The exact dataset name for daily station observations (e.g. something
like "daggegevens" / "etmaalgegevens" / a versioned in-situ observations
dataset) changes across KNMI's catalog and is worth confirming directly at
https://dataplatform.knmi.nl/ before wiring this into a scheduled job — get
the exact dataset name + version from the dataset's own page, since KNMI
hosts dozens of similarly-named datasets.
"""

from __future__ import annotations

import os
from typing import Any

import requests

BASE_URL = "https://api.dataplatform.knmi.nl/open-data/v1"


class KNMIApiClient:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.environ.get("KNMI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "KNMI_API_KEY not set. Get one (anonymous or registered) at "
                "https://developer.dataplatform.knmi.nl/ and put it in your .env file."
            )
        self._session = requests.Session()
        self._session.headers.update({"Authorization": self.api_key})

    def list_files(self, dataset_name: str, dataset_version: str,
                    params: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """List available files for a dataset (optionally filtered, e.g. by
        a `begin`/`end` date range or `maxKeys` — see KNMI's Swagger docs
        for the exact filter params supported per dataset)."""
        url = f"{BASE_URL}/datasets/{dataset_name}/versions/{dataset_version}/files"
        resp = self._session.get(url, params=params or {}, timeout=30)
        resp.raise_for_status()
        return resp.json().get("files", [])

    def get_download_url(self, dataset_name: str, dataset_version: str,
                          filename: str) -> str:
        """Get a short-lived, presigned download URL for one file."""
        url = (f"{BASE_URL}/datasets/{dataset_name}/versions/{dataset_version}"
               f"/files/{filename}/url")
        resp = self._session.get(url, timeout=30)
        resp.raise_for_status()
        return resp.json()["temporaryDownloadUrl"]

    def download_file(self, download_url: str) -> bytes:
        """Download the actual file content from a presigned URL.

        No auth header needed here — the presigned URL carries its own
        short-lived authorization.
        """
        resp = requests.get(download_url, timeout=60)
        resp.raise_for_status()
        return resp.content
