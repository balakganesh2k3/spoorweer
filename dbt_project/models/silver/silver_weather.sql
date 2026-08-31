-- Silver: answers "is this data correct?" for weather, same contract as
-- silver_delays.sql / silver_disruptions.sql. Dedup is needed because each
-- bronze pull re-downloads the ENTIRE archive — the same
-- (station, observation_date) shows up in every pull since ingestion
-- began, and we only want the most recently ingested version of each.

with deduped as (
    select
        *,
        row_number() over (
            partition by station, observation_date
            order by ingested_at desc
        ) as rn
    from {{ ref('stg_knmi_weather') }}
)

select
    station,
    observation_date,
    avg_temp_c,
    precipitation_mm,
    wind_direction_deg,
    wind_speed_ms,
    relative_humidity_pct,
    evapotranspiration_mm,
    pressure_hpa,
    ingested_at
from deduped
where rn = 1
  and station is not null
  and observation_date is not null