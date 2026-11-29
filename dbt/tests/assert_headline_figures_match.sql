-- The figures quoted in the README and LinkedIn post must still come out of the models.
-- Pinned to the release they were taken from; other releases are skipped (past figures get revised).

with expected as (
    select * from {{ ref('expected_headlines') }}
),

actual as (
    select release_period, nationality, year, route, 'issued' as metric, issued as actual_value
    from {{ ref('mart_route_year') }}
    union all
    select release_period, nationality, year, route, 'issued_main', issued_main
    from {{ ref('mart_route_year') }}
    union all
    select release_period, nationality, year, route, 'issued_dependant', issued_dependant
    from {{ ref('mart_route_year') }}
)

select e.*, a.actual_value
from expected e
join (select distinct release_period from {{ ref('mart_route_year') }}) r using (release_period)
left join actual a using (release_period, nationality, year, route, metric)
where a.actual_value is distinct from e.expected_value
