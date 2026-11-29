-- Analysis-ready quarterly facts for Nigeria and the comparison countries, from the first analysis year.

select
    q.*,
    c.iso3,
    c.role,
    c.display_order
from {{ ref('int_visa_quarterly') }} q
join {{ ref('countries') }} c using (nationality)
where q.year >= {{ var('first_year') }}
