-- Every quarter from the first to the last must be present, overall and for each of our countries
-- (from the first analysis year). Returns the missing quarters.

with bounds as (
    select min(quarter_start) as first_q, max(quarter_start) as last_q
    from {{ ref('stg_ho_visa_outcomes') }}
),

expected as (
    select cast(q as date) as quarter_start
    from bounds, range(first_q, last_q + interval 1 day, interval 3 month) t(q)
),

overall_missing as (
    select 'all nationalities' as scope, e.quarter_start
    from expected e
    left join (select distinct quarter_start from {{ ref('stg_ho_visa_outcomes') }}) o using (quarter_start)
    where o.quarter_start is null
),

country_missing as (
    select c.nationality as scope, e.quarter_start
    from expected e
    cross join {{ ref('countries') }} c
    left join (select distinct nationality, quarter_start from {{ ref('fct_visa_quarterly') }}) f
           on f.nationality = c.nationality and f.quarter_start = e.quarter_start
    where year(e.quarter_start) >= {{ var('first_year') }}
      and f.quarter_start is null
)

select * from overall_missing
union all
select * from country_missing
