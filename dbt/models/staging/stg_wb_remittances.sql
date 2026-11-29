-- World Bank remittances, one row per country and year.

select
    country_code                                                         as iso3,
    country                                                              as wb_country_name,
    cast(year as integer)                                                as year,
    max(value) filter (where measure = 'remittances_usd')                as remittances_usd,
    max(value) filter (where measure = 'remittances_pct_gdp')            as remittances_pct_gdp
from {{ source('raw', 'wb_remittances') }}
group by all
