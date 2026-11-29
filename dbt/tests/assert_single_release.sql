-- Applications, outcomes and the summary tables must all come from the same Home Office release.

with releases as (
    select distinct release_period from {{ ref('stg_ho_visa_outcomes') }}
    union
    select distinct release_period from {{ ref('stg_ho_visa_applications') }}
    union
    select distinct release_period from {{ ref('stg_ho_summary_by_nationality') }}
)

select count(*) as releases, string_agg(release_period, ' | ') as found
from releases
having count(*) <> 1
