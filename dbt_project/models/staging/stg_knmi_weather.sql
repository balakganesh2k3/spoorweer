-- Staging for KNMI weather. NetCDF parsing happens in a separate Python
-- step (ingestion/parse_knmi_netcdf.py) since DuckDB can't read NetCDF
-- directly — this model reads that step's parquet output, not raw bronze.
-- Confirmed against a real file: this dataset is a single archive file
-- (1951-present, 49 stations) re-pulled in full each run, not per-date
-- files — see ingest_weather.py for why bronze is partitioned by pull
-- date rather than observation date.

select
    station,
    observation_date::date  as observation_date,
    avg_temp_c,
    precipitation_mm,
    wind_direction_deg,
    wind_speed_ms,
    relative_humidity_pct,
    evapotranspiration_mm,
    pressure_hpa,
    ingested_at::timestamp  as ingested_at
from read_parquet('../data/pre_silver/knmi_weather/dt=*/weather.parquet')