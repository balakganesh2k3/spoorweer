-- Staging: 1:1 with bronze, just flattening JSON + light typing. No cleaning
-- decisions happen here — that's silver's job (mirrors stg_ns_departures.sql).
--
-- CONFIRMED SCHEMA VARIATION (was a speculative caveat, now verified against
-- a real record): NS disruptions come in structurally different shapes by
-- type. MAINTENANCE/DISRUPTION-type records are time-bound, with a genuine
-- cause and window living inside `timespans[0]` (see cause_label/cause_type
-- below). CALAMITY-type records are general advisories with NO timespans,
-- start, end, or cause at all — just a title, description, and buttons
-- (confirmed via a real "Vakantie voorbij..." CALAMITY record, which has
-- none of these fields). This isn't missing data to work around; CALAMITY
-- records genuinely don't carry a time window or cause in this API. Silver
-- deliberately excludes them from cause/date analysis for this reason —
-- see silver_disruptions.sql.
with raw as (
    select *
    from read_json_auto(
        '{{ bronze_path("ns_disruptions") }}',
        filename = true
    )
),

unnested as (
    select
        partition_date,
        ingested_at,
        unnest(records) as record
    from raw
)

select
    partition_date::date         as partition_date,
    record->>'id'                as disruption_id,
    record->>'type'              as disruption_type,
    record->>'title'             as title,
    (record->>'start')::timestamptz as start_ts,
    (record->>'end')::timestamptz   as end_ts,
    record->'timespans'->0->'cause'->>'label'    as cause_label,
    record->'timespans'->0->'cause'->>'type'     as cause_type,
    record->>'situation'         as situation_text,
    ingested_at::timestamp       as ingested_at
from unnested