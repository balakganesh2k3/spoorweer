-- Silver: answers "is this data correct?", not "what does it mean for the
-- business?". Cleaning decisions made explicit here:
--   1. A departure with no actual_departure_ts hasn't happened yet (still
--      scheduled) — NOT the same thing as a bad record. We keep the row but
--      leave delay_minutes null rather than coercing it to 0, since 0 would
--      falsely claim "on time".
--   2. Deduplicate on (station_code, train_name, planned_departure_ts) —
--      the natural key for "one specific train's scheduled departure from
--      one station" — keeping the most recently ingested snapshot per key,
--      since NS departures get re-polled repeatedly as a train approaches.

with deduped as (
    select
        *,
        row_number() over (
            partition by station_code, train_name, planned_departure_ts
            order by ingested_at desc
        ) as rn
    from {{ ref('stg_ns_departures') }}
)

select
    partition_date,
    station_code,
    train_name,
    direction,
    train_category,
    planned_departure_ts,
    actual_departure_ts,
    case
        when actual_departure_ts is not null
            then datediff('minute', planned_departure_ts, actual_departure_ts)
        else null
    end as delay_minutes,
    ingested_at
from deduped
where rn = 1
  and planned_departure_ts is not null   -- a row with no planned time isn't a real scheduled departure
  and station_code is not null
