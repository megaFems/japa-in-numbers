-- One row per country x year ending September x route. Compares like with like when the
-- latest calendar year is incomplete (e.g. year ending Sep 2026 vs year ending Sep 2025).
-- Only complete four-quarter windows are kept.

with windows as (
    select *
    from {{ ref('int_visa_quarterly') }}
    where year_ending_sep >= {{ var('first_year') }}
)

select
    w.nationality,
    c.iso3,
    c.role,
    c.display_order,
    w.year_ending_sep,
    'Year ending Sep ' || w.year_ending_sep as period_label,
    w.route,
    {{ visa_metrics() }},
    max(w.release_period) as release_period
from windows w
join {{ ref('countries') }} c using (nationality)
group by w.nationality, c.iso3, c.role, c.display_order, w.year_ending_sep, w.route
having count(distinct w.quarter_label) = 4
