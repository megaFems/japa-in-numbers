-- The detailed data must reproduce every row of the official summary tables exactly
-- (applications, issued, refused) for the latest year ending, for all 80 nationality x route rows.

with latest as (
    select max(quarter_start) as last_q from {{ ref('stg_ho_visa_outcomes') }}
),

window_rows as (
    select o.*
    from {{ ref('stg_ho_visa_outcomes') }} o, latest
    where o.quarter_start > latest.last_q - interval 12 month
),

window_apps as (
    select a.*
    from {{ ref('stg_ho_visa_applications') }} a, latest
    where a.quarter_start > latest.last_q - interval 12 month
),

route_map as (
    -- how each summary sheet maps onto the detailed data
    select 'Work' as summary_route, 'route' as level, 'Work' as value union all
    select 'Family', 'route', 'Family' union all
    select 'Visitor', 'route', 'Visitor' union all
    select 'Sponsored study', 'visa_type', 'Sponsored study'
),

detail as (
    select m.summary_route, w.nationality,
           sum(w.decisions) filter (where w.outcome = 'Issued')  as issued,
           sum(w.decisions) filter (where w.outcome = 'Refused') as refused
    from window_rows w
    join route_map m
      on (m.level = 'route' and w.route = m.value) or (m.level = 'visa_type' and w.visa_type = m.value)
    group by all
),

detail_apps as (
    select m.summary_route, a.nationality, sum(a.applications) as applications
    from window_apps a
    join route_map m
      on (m.level = 'route' and a.route = m.value) or (m.level = 'visa_type' and a.visa_type = m.value)
    group by all
)

select s.summary_route, s.nationality,
       s.applications, da.applications as applications_detail,
       s.issued,       d.issued       as issued_detail,
       s.refused,      d.refused      as refused_detail
from {{ ref('stg_ho_summary_by_nationality') }} s
left join detail d      using (summary_route, nationality)
left join detail_apps da using (summary_route, nationality)
where s.applications is distinct from da.applications
   or s.issued       is distinct from d.issued
   or s.refused      is distinct from d.refused
