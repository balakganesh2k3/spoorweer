-- Staging: 1:1 with bronze, just flattening JSON + light typing. No cleaning
-- decisions happen here (no dropping nulls, no fixing names) — that's silver's
-- job. This layer exists so silver models query a normal table, not raw JSON.

with raw as (
    select *
    from read_json_auto(
        '{{ bronze_path("ns_departures_*") }}',
        filename = true
    )
),

unnested as (
    select
        source,
        partition_date,
        ingested_at,
        metadata,
        unnest(records) as record
    from raw
)

select
    partition_date::date                                as partition_date,
    metadata->>'station_code'                            as station_code,
    record->>'direction'                                 as direction,
    record->>'name'                                       as train_name,
    (record->'plannedDateTime')::timestamp                as planned_departure_ts,
    (record->'actualDateTime')::timestamp                  as actual_departure_ts,
    record->'product'->>'shortCategoryName'                as train_category,
    ingested_at::timestamp                                  as ingested_at
from unnested
