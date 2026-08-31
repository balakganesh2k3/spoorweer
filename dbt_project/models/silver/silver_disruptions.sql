-- Silver: answers "is this data correct?" for disruptions, same contract as
-- silver_delays.sql. Two cleaning decisions made explicit here:
--
--   1. Dedup on (disruption_id, partition_date) — a multi-day disruption
--      (e.g. the Aug 6-23 werkzaamheden entry) shows up in EVERY daily
--      bronze snapshot across its whole window, so the natural key for "one
--      disruption's state as reported on one day" is the pair, not the
--      disruption_id alone. Keeping disruption_id alone would collapse a
--      real multi-day disruption down to a single day and break the daily
--      join this model exists to support.
--
--   2. is_active_on_partition_date: being present in a day's /disruptions
--      API response does NOT mean the disruption was active ON that date —
--      NS returns current + upcoming disruptions in one call, so a
--      not-yet-started or already-ended entry can still appear. We only
--      want rows where partition_date genuinely falls inside
--      [start_ts, end_ts] when computing daily counts downstream.

with deduped as (
    select
        *,
        row_number() over (
            partition by disruption_id, partition_date
            order by ingested_at desc
        ) as rn
    from {{ ref('stg_ns_disruptions') }}
),

cleaned as (
    select
        partition_date,
        disruption_id,
        disruption_type,
        title,
        start_ts,
        end_ts,
        cause_label,
        cause_type,
        situation_text,
        ingested_at
    from deduped
    where rn = 1
      and disruption_id is not null
      and start_ts is not null   -- can't tell when a disruption was active without a start time
)

select
    partition_date,
    disruption_id,
    disruption_type,
    title,
    start_ts,
    end_ts,
    cause_label,
    cause_type,
    situation_text,
    -- Bucketed off cause_label text (Dutch), the only field we've confirmed
    -- populated end-to-end so far (see stg_ns_disruptions.sql caveat re:
    -- cause_type's real enum values being unconfirmed). Pattern list should
    -- grow as real cause_label values are observed in production data —
    -- this is a starting set covering what we've actually seen, not a
    -- guessed-complete taxonomy.
    case
        when cause_label is null then 'unknown'
        when cause_label ilike '%weer%' then 'weather'
        when cause_label ilike '%werkzaamheden%' or cause_label ilike '%onderhoud%' then 'planned_engineering'
        when cause_label ilike '%sein%' or cause_label ilike '%stroom%'
             or cause_label ilike '%storing%' or cause_label ilike '%techni%'
             or cause_label ilike '%defect%' then 'technical_failure'
        when cause_label ilike '%aanrijding%' or cause_label ilike '%persoon%'
             or cause_label ilike '%ongeval%' then 'incident'
        else 'other'
    end as cause_category,
    (partition_date between start_ts::date and coalesce(end_ts::date, partition_date))
        as is_active_on_partition_date,
    ingested_at
from cleaned