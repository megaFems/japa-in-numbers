-- Nigeria had 7,732 outcome rows in the September 2026 release, growing by roughly 100 a quarter.
-- Far fewer or far more means the file changed shape (e.g. a renamed nationality or a broken read).

select count(*) as nigeria_rows
from {{ ref('stg_ho_visa_outcomes') }}
where nationality = '{{ var("focus_country") }}'
having count(*) not between 7000 and 10000
