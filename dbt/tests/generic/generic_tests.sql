{#- Each test returns the rows that break the rule; any row fails the run. -#}

{% test unique_combination(model, columns) %}
-- No two rows share the same key. This also proves the Home Office 'All' applicant type
-- is its own category, not a total sitting next to its parts.
select {{ columns | join(', ') }}, count(*) as n
from {{ model }}
group by {{ columns | join(', ') }}
having count(*) > 1
{% endtest %}

{% test non_negative(model, column_name) %}
select * from {{ model }} where {{ column_name }} < 0
{% endtest %}

{% test between_zero_and_one(model, column_name) %}
select * from {{ model }} where {{ column_name }} < 0 or {{ column_name }} > 1
{% endtest %}
