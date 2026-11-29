-- One row per country x calendar year x route (Study, Work, Family, Visitor, Other).

with latest as (
    select
        max(year)                                         as latest_year,
        max(quarter_num) filter (where year = (select max(year) from {{ ref('fct_visa_quarterly') }}))
                                                          as latest_q
    from {{ ref('fct_visa_quarterly') }}
)

select
    f.nationality,
    f.iso3,
    f.role,
    f.display_order,
    f.year,
    f.route,
    count(distinct f.quarter_num)                                as quarters,
    {{ visa_metrics() }},
    (f.year = l.latest_year and l.latest_q < 4)                  as is_partial_year,
    case when f.year = l.latest_year and l.latest_q < 4
         then 'Jan-' || ['Mar', 'Jun', 'Sep'][l.latest_q] || ' ' || f.year || ', provisional'
         else cast(f.year as varchar) end                        as period_label,
    max(f.release_period)                                        as release_period
from {{ ref('fct_visa_quarterly') }} f
cross join latest l
group by f.nationality, f.iso3, f.role, f.display_order, f.year, f.route, l.latest_year, l.latest_q
