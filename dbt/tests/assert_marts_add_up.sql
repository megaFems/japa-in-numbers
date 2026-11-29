-- The yearly mart must hold exactly the same totals as the quarterly facts it is built from
-- (nothing dropped, nothing counted twice).

with q as (
    select nationality, year, sum(issued) as issued, sum(refused) as refused, sum(applications) as applications
    from {{ ref('fct_visa_quarterly') }} group by all
),

y as (
    select nationality, year, issued, refused, applications
    from {{ ref('mart_country_year') }}
)

select *
from q full outer join y using (nationality, year)
where q.issued is distinct from y.issued
   or q.refused is distinct from y.refused
   or q.applications is distinct from y.applications
