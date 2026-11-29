-- Official summary tables, used only to reconcile the detailed data.
-- Summary "granted" = detailed outcome 'Issued'; summary "decisions" = Issued + Refused.

select
    summary_sheet,
    route                       as summary_route,
    nationality,
    cast(applications as bigint) as applications,
    cast(decisions as bigint)    as decisions,
    cast("granted" as bigint)    as issued,
    cast(refused as bigint)      as refused,
    release_period
from {{ source('raw', 'ho_summary_by_nationality') }}
