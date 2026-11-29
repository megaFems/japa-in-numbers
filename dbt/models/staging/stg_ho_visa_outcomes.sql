-- One row per quarter x nationality x visa type x applicant type x outcome.
-- 'All' in applicant_type means "not split into main applicant and dependant" (e.g. Visitor, Family);
-- it is NOT a total of the other two, so every row can be added safely.

select
    cast(year as integer)                                   as year,
    cast(right(quarter, 1) as integer)                      as quarter_num,
    quarter                                                 as quarter_label,
    make_date(cast(year as integer),
              3 * cast(right(quarter, 1) as integer) - 2, 1) as quarter_start,
    nationality,
    region,
    visa_type_group                                         as route,
    visa_type,
    visa_type_subgroup,
    case applicant_type
        when 'Main Applicant' then 'Main applicant'
        when 'Dependant'      then 'Dependant'
        when 'All'            then 'Not split'
    end                                                     as applicant_type,
    case_outcome                                            as outcome,
    cast(decisions as bigint)                               as decisions,
    release_period
from {{ source('raw', 'ho_visa_outcomes') }}
