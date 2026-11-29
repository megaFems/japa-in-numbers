{% docs metric_definitions %}
Every metric is computed once, in the `visa_metrics` macro, so all tables agree.

| Metric | Definition |
|---|---|
| **issued** | Visas granted (Home Office outcome *Issued*). |
| **refused** | Applications refused. |
| **decisions** | issued + refused. Withdrawn and lapsed cases are left out, as in the Home Office summary tables. |
| **grant_rate** | issued / (issued + refused). The Home Office's own definition. |
| **issued_main / issued_dependant** | Visas issued to main applicants / to family members (dependants) applying with them. |
| **issued_not_split** | Visas on routes the Home Office does not split by applicant type (e.g. Visitor, Family). |
| **dependant_share** | issued_dependant / (issued_main + issued_dependant). Only routes that are split. |
| **dependants_per_main** | issued_dependant / issued_main. Above 1 means more dependants than main applicants. |
| **applications** | Applications made in the period (Vis_D01). Not the same cases as the decisions in that period. |
{% enddocs %}
