# Architecture

## Data flow

```
NS API ─┐                                            ┌─> Power BI
         ├─> bronze (raw) ─> silver (clean+tested) ─>│
KNMI API─┘                                            └─> Streamlit
```

## Layer responsibilities

| Layer  | Question it answers               | Where |
|--------|-------------------------------------|-------|
| Bronze | "What did the API actually send?"   | `ingestion/` writing to `data/bronze/` (local) or ADLS `bronze` filesystem (Azure) |
| Silver | "Is this data correct?"             | `dbt_project/models/silver/` |
| Gold   | "What does this mean for the business?" | `dbt_project/models/gold/` |

## Known open questions (tracked honestly, not hidden)

1. **NS `/departures` is live-only, not historically queryable.** Ingestion
   needs to run frequently intraday and accumulate snapshots per day, not
   run once per day expecting a full day's data in one call. See the
   caveat in `ingestion/ingest_delays.py`.
2. **KNMI dataset name/format not yet confirmed.** `DATASET_NAME` in
   `ingestion/ingest_weather.py` is a placeholder pending confirmation
   against the live catalog at dataplatform.knmi.nl — and the file format
   (NetCDF vs text) determines whether `silver_weather.sql` can be plain
   SQL or needs a Python parsing step first.
3. **API terms of service for data retention** — worth confirming NS's and
   KNMI's terms permit storing a persistent bronze copy before this touches
   real scheduled infrastructure, not just ad hoc local testing.

## Why DuckDB before Azure

dbt needs *something* to run SQL against. Standing up Azure Synapse/Fabric
just to test a `GROUP BY` is slow and costly for iteration. DuckDB reads the
local bronze JSON files directly and behaves close enough to a real
warehouse (ANSI SQL) that migrating the profile later is a config change,
not a rewrite.
