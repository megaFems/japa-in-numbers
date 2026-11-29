{#- Shared metric definitions, so every mart computes them the same way.
    Input rows must carry: issued, refused, withdrawn, lapsed, applications, applicant_type. -#}
{% macro visa_metrics() %}
    sum(applications)                                                     as applications,
    sum(issued)                                                           as issued,
    sum(issued) filter (where applicant_type = 'Main applicant')          as issued_main,
    sum(issued) filter (where applicant_type = 'Dependant')               as issued_dependant,
    sum(issued) filter (where applicant_type = 'Not split')               as issued_not_split,
    sum(refused)                                                          as refused,
    sum(withdrawn)                                                        as withdrawn,
    sum(lapsed)                                                           as lapsed,
    sum(issued) + sum(refused)                                            as decisions,
    {{ safe_ratio('sum(issued)', 'sum(issued) + sum(refused)') }}         as grant_rate,
    {{ safe_ratio("sum(issued) filter (where applicant_type = 'Dependant')",
                  "sum(issued) filter (where applicant_type in ('Main applicant', 'Dependant'))") }}
                                                                          as dependant_share,
    {{ safe_ratio("sum(issued) filter (where applicant_type = 'Dependant')",
                  "sum(issued) filter (where applicant_type = 'Main applicant')") }}
                                                                          as dependants_per_main
{% endmacro %}

{% macro safe_ratio(numerator, denominator) %}
    case when ({{ denominator }}) > 0 then round(({{ numerator }}) * 1.0 / ({{ denominator }}), 4) end
{% endmacro %}
