-- Gold: shaped around the actual question, not around how the sources
-- happened to structure their data. This is what Power BI / Streamlit
-- reads from — nothing downstream should ever need to touch silver directly.
--
-- DESIGN DECISION — weather is aggregated to a NATIONAL daily average,
-- not joined per-station. Reason: silver_delays.station_code is an NS
-- railway station code (e.g. 'ASD'), while silver_weather.station is a
-- KNMI meteorological station number (e.g. 240) — different ID systems
-- entirely, with no direct match. A real per-station join would need a
-- station-to-nearest-weather-station mapping table, which is out of scope
-- for the question this model answers ("does weather correlate with
-- delays", not "does THIS station's local weather correlate with THIS
-- station's delays"). If station-level precision is ever needed, that
-- mapping table is the next thing to build — this simplification is a
-- deliberate, documented choice, not an oversight.

with daily_delays as (
    select
        partition_date                          as delay_date,
        station_code,
        count(*)                                  as total_departures,
        count(delay_minutes)                       as departures_with_known_status,
        avg(delay_minutes)                          as avg_delay_minutes,
        max(delay_minutes)                           as max_delay_minutes,
        sum(case when delay_minutes >= 5 then 1 else 0 end) as delayed_5plus_count
    from {{ ref('silver_delays') }}
    group by 1, 2
),

national_weather as (
    select
        observation_date,
        avg(avg_temp_c)       as avg_temp_c,
        avg(precipitation_mm) as precipitation_mm,
        avg(wind_speed_ms)    as wind_speed_ms
    from {{ ref('silver_weather') }}
    group by 1
)

select
    d.delay_date,
    d.station_code,
    d.total_departures,
    d.avg_delay_minutes,
    d.max_delay_minutes,
    d.delayed_5plus_count,
    round(d.delayed_5plus_count::float / nullif(d.departures_with_known_status, 0), 3)
        as pct_delayed_5plus,
    w.avg_temp_c,
    w.precipitation_mm,
    w.wind_speed_ms,
    -- disruptions join lets you tell "delayed because of weather" apart
    -- from "delayed because of planned engineering" on the same day
    eng.disruption_count as planned_engineering_disruption_count
from daily_delays d
left join national_weather w on w.observation_date = d.delay_date
left join (
    select disruption_date, disruption_count
    from {{ ref('gold_disruptions_by_cause_daily') }}
    where cause_category = 'planned_engineering'
) eng on eng.disruption_date = d.delay_date