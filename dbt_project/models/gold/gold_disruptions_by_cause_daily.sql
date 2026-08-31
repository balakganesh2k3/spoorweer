-- Gold: one row per (date, cause_category), shaped specifically so it can
-- left-join onto gold_delay_weather_daily.delay_date. That join is the
-- whole point of this model: avg_delay_minutes alone can't tell you WHY a
-- day's delays were elevated — this table lets you see, e.g., "Aug 19 had
-- high avg_delay_minutes AND a planned_engineering entry active that day",
-- which correctly warns against attributing that day's delay to weather.
--
-- Filtered to is_active_on_partition_date = true (see silver_disruptions.sql)
-- so a disruption doesn't get counted on days the API merely mentioned it
-- (e.g. a future planned entry) rather than days it was actually in effect.

select
    partition_date       as disruption_date,
    cause_category,
    count(distinct disruption_id) as disruption_count,
    min(start_ts)                 as earliest_start_ts,
    max(coalesce(end_ts, start_ts)) as latest_end_ts
from {{ ref('silver_disruptions') }}
where is_active_on_partition_date
group by 1, 2