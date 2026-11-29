-- Nigeria and comparison countries, all years, at quarter x visa type x applicant type.
-- Outcomes are pivoted into columns and joined to applications.

with countries as (
    select nationality from {{ ref('countries') }}
),

outcomes as (
    select
        year, quarter_num, quarter_label, quarter_start, nationality, route, visa_type, applicant_type,
        sum(decisions) filter (where outcome = 'Issued')    as issued,
        sum(decisions) filter (where outcome = 'Refused')   as refused,
        sum(decisions) filter (where outcome = 'Withdrawn') as withdrawn,
        sum(decisions) filter (where outcome = 'Lapsed')    as lapsed,
        max(release_period)                                 as release_period
    from {{ ref('stg_ho_visa_outcomes') }}
    where nationality in (select nationality from countries)
    group by all
),

applications as (
    select
        year, quarter_num, quarter_label, quarter_start, nationality, route, visa_type, applicant_type,
        sum(applications)   as applications,
        max(release_period) as release_period
    from {{ ref('stg_ho_visa_applications') }}
    where nationality in (select nationality from countries)
    group by all
)

select
    year, quarter_num, quarter_label, quarter_start, nationality, route, visa_type, applicant_type,
    coalesce(a.applications, 0) as applications,
    coalesce(o.issued, 0)       as issued,
    coalesce(o.refused, 0)      as refused,
    coalesce(o.withdrawn, 0)    as withdrawn,
    coalesce(o.lapsed, 0)       as lapsed,
    -- year ending September: Q4 belongs to the next year's window
    case when quarter_num = 4 then year + 1 else year end as year_ending_sep,
    coalesce(o.release_period, a.release_period) as release_period
from outcomes o
full outer join applications a
    using (year, quarter_num, quarter_label, quarter_start, nationality, route, visa_type, applicant_type)
