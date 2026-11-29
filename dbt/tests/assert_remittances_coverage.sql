-- Nigeria must have a remittance figure for every year from the first analysis year
-- up to the latest year the World Bank has published for it.

with nga as (
    select year, remittances_usd from {{ ref('stg_wb_remittances') }} where iso3 = 'NGA'
),

last_year as (
    select max(year) as y from nga where remittances_usd is not null
)

select g.y as year
from last_year, range({{ var('first_year') }}, last_year.y + 1) g(y)
left join nga on nga.year = g.y
where nga.remittances_usd is null
