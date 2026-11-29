-- One row per country x calendar year, all routes together, with remittances alongside.

with visas as (
    select
        nationality, iso3, role, display_order, year,
        bool_or(is_partial_year)                                   as is_partial_year,
        max(period_label)                                          as period_label,
        sum(applications)                                          as applications,
        sum(issued)                                                as issued,
        sum(issued_main)                                           as issued_main,
        sum(issued_dependant)                                      as issued_dependant,
        sum(refused)                                               as refused,
        sum(issued) + sum(refused)                                 as decisions,
        {{ safe_ratio('sum(issued)', 'sum(issued) + sum(refused)') }} as grant_rate,
        sum(issued) filter (where route = 'Study')                 as study_issued,
        sum(issued) filter (where route = 'Work')                  as work_issued,
        max(release_period)                                        as release_period
    from {{ ref('mart_route_year') }}
    group by nationality, iso3, role, display_order, year
)

select
    v.*,
    r.remittances_usd,
    round(r.remittances_usd / 1e9, 2) as remittances_usd_bn,
    r.remittances_pct_gdp
from visas v
left join {{ ref('stg_wb_remittances') }} r using (iso3, year)
