"""
Thin client for the NS (Nederlandse Spoorwegen) Reisinformatie API.

Deliberately dumb: this file does ONE thing — call the API and return raw
JSON. No cleaning, no reshaping, no business logic. That belongs in the
silver layer. Keeping this client "dumb" is what makes bronze bronze: an
untouched copy of exactly what the API sent.

Auth: NS's gateway (an Azure API Management instance) expects your
subscription key in the `Ocp-Apim-Subscription-Key` header, not a bearer
token or query param.

NOTE ON ENDPOINT PATHS: NS has renamed its base API path before (e.g.
"reisinformatie-api" vs "public-reisinformatie") and bumped disruptions
from v2 to v3. Verify the current path at https://apiportal.ns.nl before
relying on this in a scheduled job — the BASE_URL below is correct as of
this writing but confirm against the portal, not this comment.
"""

from __future__ import annotations

import os
from typing import Any

import requests

BASE_URL = "https://gateway.apiportal.ns.nl/reisinformatie-api/api"


class NSApiClient:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.environ.get("NS_API_KEY")
        if not self.api_key:
            raise ValueError(
                "NS_API_KEY not set. Register at https://apiportal.ns.nl/ "
                "and put the key in your .env file."
            )
        self._session = requests.Session()
        self._session.headers.update({"Ocp-Apim-Subscription-Key": self.api_key})

    def get_departures(self, station_code: str) -> list[dict[str, Any]]:
        """Current departures for a station, including planned vs actual times.

        This is the endpoint you'd use to compute per-train delay: compare
        `plannedDateTime` to `actualDateTime` on each departure.
        """
        resp = self._session.get(
            f"{BASE_URL}/v2/departures",
            params={"station": station_code},
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json().get("payload", {}).get("departures", [])

    def get_disruptions(self, is_active: bool | None = None) -> list[dict[str, Any]]:
        """Current disruptions and planned maintenance across the network."""
        params: dict[str, Any] = {}
        if is_active is not None:
            params["isActive"] = str(is_active).lower()
        resp = self._session.get(
            f"{BASE_URL}/v3/disruptions",
            params=params,
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()

    def get_stations(self) -> list[dict[str, Any]]:
        """Full station list — used as a reference/dimension table, not a
        daily bronze pull. Station codes/names rarely change."""
        resp = self._session.get(f"{BASE_URL}/v2/stations", timeout=30)
        resp.raise_for_status()
        return resp.json().get("payload", [])
