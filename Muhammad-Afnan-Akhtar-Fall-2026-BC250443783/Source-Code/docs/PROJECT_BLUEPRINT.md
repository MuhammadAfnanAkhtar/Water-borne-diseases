# CS619 Project Blueprint
## Disease Surveillance and Early-Warning Platform – Early Warnings

**Document type:** Software Requirements Specification, Solution Architecture, Database Design, Implementation Plan  
**Target:** CS619 Fall 2026  
**Architecture:** Modular monolith  
**Recommended stack:** Python 3.12+, Django 5.x, Django REST Framework, PostgreSQL, Bootstrap 5, Chart.js  
**Hardware requirement:** None

> **Approval caveat:** This is a comprehensive proposed engineering blueprint based on the project title and the requirements discussed so far. The official supervisor-provided project specification has not been reviewed. Before treating any item as mandatory, compare this blueprint with the official Project #67 PDF and obtain supervisor approval for material scope or algorithm choices.

---

# 1. Executive summary

The Disease Surveillance and Early-Warning Platform is a secure, role-based web application for collecting disease case reports, aggregating surveillance data by disease, facility, district, and reporting period, identifying unusual increases using transparent configurable rules, issuing early-warning alerts, and supporting authorized public-health staff in reviewing and documenting those alerts.

The platform is a decision-support tool. It does **not** diagnose patients, confirm outbreaks, replace epidemiologists, or automatically prescribe public-health interventions. An alert indicates a signal requiring human review.

## 1.1 Core outcomes
- Capture structured disease case reports from authorized healthcare facilities.
- Maintain disease, district, facility, and reporting-period reference data.
- Validate and aggregate reports without exposing unnecessary patient-identifiable data.
- Compare current counts against an approved baseline.
- Generate traceable alerts with severity, evidence, and rule version.
- Let authorized officers acknowledge, investigate, escalate, resolve, or dismiss alerts.
- Present dashboards, trend charts, filters, and downloadable reports.
- Preserve audit trails for important user and data changes.

## 1.2 Design principles
1. Privacy by design: collect the minimum personal data required; prefer aggregate reporting.
2. Explainability: every alert must show the rule, baseline, observed count, threshold, and period used.
3. Human oversight: authorized staff review and disposition alerts.
4. Data quality: validate reporting periods, facility/district ownership, duplicates, and missing values.
5. Reproducibility: retain alert calculation inputs and algorithm version.
6. Maintainability: modular Django apps, migrations, tests, and documented setup.
7. Local-first development: the complete project runs on a standard laptop with software only.

---

# 2. Scope and boundaries

## 2.1 In scope
- Authentication, role and permission management.
- District and healthcare-facility management.
- Disease catalogue management.
- Case-level or aggregate disease reporting (select one mode for the approved scope; the recommended default is aggregate weekly/daily facility reporting to reduce sensitive data).
- Report validation, review, approval, rejection, and correction history.
- Disease surveillance dashboard.
- Rule-based early-warning detection.
- Alert assignment, acknowledgement, investigation, escalation, resolution, and dismissal.
- In-app notifications; email as configurable optional integration.
- Search, filters, CSV/Excel/PDF exports.
- Audit logs.
- Seed data for demonstration.
- Automated tests and deployment documentation.

## 2.2 Out of scope for the initial release
- Clinical diagnosis or treatment recommendations.
- Direct integration with government health information systems unless approved and documented.
- Real-time patient tracking.
- IoT sensors, cameras, drones, or any physical hardware.
- Training a custom deep-learning model.
- Public release of identifiable patient information.
- Automatic declaration of an outbreak.
- SMS gateway fees or paid third-party services unless separately approved.

## 2.3 Assumptions requiring confirmation
- The supervisor permits a rule-based/statistical early-warning engine.
- Initial demonstration data may be synthetic and clearly labelled.
- Districts and facilities are managed by platform administrators.
- Each facility belongs to one district.
- Reports are submitted for a defined disease, facility, and reporting period.
- A district health officer sees only assigned district data; national/central management sees authorized cross-district summaries.
- Threshold values are configurable and are not presented as official public-health thresholds unless sourced and approved.

---

# 3. Users, roles, and authorization

Use Django Groups and granular permissions. Do not rely only on hiding buttons in the frontend; enforce permissions on every backend view/API.

## 3.1 Roles
### Super Administrator
- Manage users, groups, roles, districts, facilities, diseases, reporting configuration, and alert rules.
- View system-wide dashboards and audit logs.
- Configure system settings.
- Cannot silently alter historical alert evidence; changes must be audited.

### Data Entry Officer / Facility Reporter
- Create and edit draft reports for assigned facility/facilities.
- Submit reports for review.
- View reports belonging to assigned facility.
- Correct reports only through an auditable correction workflow.
- Cannot configure alert rules or view other facilities' restricted records.

### District Health Officer
- View reports and aggregate analytics for assigned district.
- Review submitted reports if the workflow requires district review.
- Receive, acknowledge, assign, investigate, escalate, resolve, or dismiss district alerts.
- Add investigation notes and action records.
- Cannot view unrelated districts unless separately granted.

### Central Health Manager / Analyst
- View authorized cross-district dashboards and comparisons.
- Review district alert status and reports.
- Export aggregated reports.
- May configure or recommend rules only if granted explicit permission.

## 3.2 Authorization matrix (high-level)

| Capability | Super Admin | Facility Reporter | District Officer | Central Manager |
|---|---:|---:|---:|---:|
| Manage users | Yes | No | No | Optional |
| Manage districts/facilities | Yes | No | No | Read |
| Manage disease catalogue | Yes | No | No | Read |
| Create facility report | Yes/optional | Assigned facility | Optional | No |
| Submit report | Yes/optional | Assigned facility | Optional | No |
| View facility reports | All | Own facility | Assigned district | Authorized all |
| View district dashboard | All | Own facility summary | Assigned district | All |
| Manage alert rules | Yes | No | No | Optional |
| Investigate district alert | All | No | Assigned district | Oversight |
| Export reports | All | Own facility | Assigned district | Authorized all |
| View audit logs | All | Own activity (optional) | Own district actions (optional) | Read/authorized |

Implement object-level filtering in querysets. A user must not gain access by changing an ID in a URL or API request.

---

# 4. Functional requirements

Use stable identifiers in requirements and map tests to them.

## 4.1 Authentication and user administration
- FR-AUTH-01: The system shall allow registered users to log in and log out.
- FR-AUTH-02: Passwords shall be stored using Django's password hashing.
- FR-AUTH-03: The system shall enforce role-based permissions.
- FR-AUTH-04: Administrators shall create, activate, deactivate, and assign users to facilities/districts.
- FR-AUTH-05: The system shall provide password reset using a configured email backend; console email is acceptable in development.
- FR-AUTH-06: The system shall record security-relevant authentication and account changes.
- FR-AUTH-07: Inactive users shall not authenticate.

## 4.2 Reference data
- FR-REF-01: Administrators shall create and maintain districts.
- FR-REF-02: Administrators shall create and maintain facilities linked to a district.
- FR-REF-03: Administrators shall maintain a disease catalogue with code, name, description, and active status.
- FR-REF-04: The system shall prevent deletion of reference records already used by historical reports; deactivate/archive instead.
- FR-REF-05: Reference data changes shall be audited.

## 4.3 Disease reports
- FR-REP-01: Authorized reporters shall create a draft report for a facility, disease, and reporting period.
- FR-REP-02: A report shall include case count and any approved supplementary counts (e.g., suspected, confirmed, hospitalized, recovered, deaths) only if included in the supervisor-approved scope.
- FR-REP-03: The system shall validate non-negative integer counts and logical constraints.
- FR-REP-04: The system shall prevent duplicate reports for the same facility, disease, period, and reporting granularity, unless a controlled revision workflow is used.
- FR-REP-05: Reporters shall submit drafts for review.
- FR-REP-06: Reviewers shall approve or reject reports with a reason.
- FR-REP-07: Approved reports shall be immutable to ordinary users; corrections shall create a new version or auditable revision.
- FR-REP-08: Users shall filter reports by disease, district, facility, date range, and status.
- FR-REP-09: The system shall display who submitted and reviewed each report and when.
- FR-REP-10: The system shall label synthetic/demo records clearly.

## 4.4 Surveillance and analytics
- FR-ANA-01: The system shall aggregate approved reports by disease, district, facility, and reporting period.
- FR-ANA-02: The dashboard shall show total cases, reporting facilities, active alerts, and reporting completeness where calculable.
- FR-ANA-03: Users shall view daily/weekly/monthly trends supported by available data.
- FR-ANA-04: Users shall compare disease counts across districts subject to permissions.
- FR-ANA-05: Every chart shall show its date range, grouping, and data source/status.
- FR-ANA-06: The system shall distinguish zero cases from missing/no report.
- FR-ANA-07: Exports shall respect the requesting user's permissions and filters.

## 4.5 Early-warning engine
- FR-WARN-01: The system shall evaluate approved reports according to active alert rules.
- FR-WARN-02: Rules shall define disease, geographic scope, reporting period, minimum baseline observations, comparison method, threshold, severity, and active dates.
- FR-WARN-03: The initial engine shall support configurable threshold and percentage-increase rules.
- FR-WARN-04: The engine shall support a minimum count threshold to reduce alerts caused by tiny denominators.
- FR-WARN-05: The engine shall create an alert only when all rule conditions are met.
- FR-WARN-06: The system shall avoid duplicate active alerts for the same rule, disease, geography, and period.
- FR-WARN-07: Each alert shall preserve observed count, baseline, threshold, percentage change (when defined), calculation window, rule version, and generated timestamp.
- FR-WARN-08: Rule evaluation shall be repeatable and idempotent.
- FR-WARN-09: The engine shall log evaluation outcomes, including no-alert outcomes, at an appropriate level.
- FR-WARN-10: Alerts shall be marked as signals for review, not confirmed outbreaks.

## 4.6 Alert management
- FR-ALERT-01: Authorized officers shall view alerts in their assigned geography.
- FR-ALERT-02: Officers shall acknowledge alerts.
- FR-ALERT-03: Officers shall assign an alert to an authorized investigator.
- FR-ALERT-04: Investigators shall add dated investigation notes and actions.
- FR-ALERT-05: Officers shall change alert status through valid transitions.
- FR-ALERT-06: Officers shall escalate, resolve, or dismiss an alert with a mandatory rationale where applicable.
- FR-ALERT-07: The system shall preserve alert status history.
- FR-ALERT-08: The system shall notify assigned users of new alerts and important status changes.

## 4.7 Notifications and reporting
- FR-NOT-01: The system shall create in-app notifications for relevant users.
- FR-NOT-02: Users shall mark notifications read/unread.
- FR-NOT-03: Email delivery shall be configurable and failure shall not erase the in-app notification.
- FR-RPT-01: Authorized users shall generate filtered reports.
- FR-RPT-02: The system shall export permitted aggregate data to CSV/XLSX.
- FR-RPT-03: The system shall generate PDF summaries.
- FR-RPT-04: Exports shall include generated timestamp, filters, and demo-data disclaimer where applicable.

## 4.8 Audit and administration
- FR-AUD-01: The system shall log important create/update/delete, approval, rule, alert, and permission events.
- FR-AUD-02: Audit records shall include actor, action, object type/id, timestamp, and safe change summary.
- FR-AUD-03: Ordinary users shall not edit or delete audit records.
- FR-ADM-01: Administrators shall configure reporting periods and alert rules.
- FR-ADM-02: Administrators shall view system health and background evaluation status.

---

# 5. Non-functional requirements

- NFR-SEC-01: Use HTTPS in production.
- NFR-SEC-02: Use Django CSRF protection, secure session settings, and secure password hashing.
- NFR-SEC-03: Validate and authorize all input on the server.
- NFR-SEC-04: Keep secrets out of source control.
- NFR-SEC-05: Use least-privilege database credentials.
- NFR-PRIV-01: Collect only data required by the approved project scope.
- NFR-PRIV-02: Prefer aggregate reports and avoid patient names, CNIC, phone, or exact addresses unless explicitly approved and justified.
- NFR-PRIV-03: Restrict exports and mask/remove direct identifiers.
- NFR-REL-01: Migrations and seed commands shall be repeatable and safe.
- NFR-REL-02: Alert evaluation shall be idempotent.
- NFR-PERF-01: Paginate large lists and add indexes for common filters.
- NFR-USE-01: Provide responsive layouts and clear validation messages.
- NFR-MAINT-01: Use modular apps, type/field clarity, docstrings for non-obvious logic, and automated tests.
- NFR-ACC-01: Use semantic labels, keyboard-accessible controls, and adequate contrast.
- NFR-OBS-01: Log errors and important processing outcomes without logging sensitive personal data.

---

# 6. Recommended application architecture

Use a modular monolith with clear boundaries:

1. `accounts`: user profile, roles, assignments, authentication extensions.
2. `locations`: districts and healthcare facilities.
3. `diseases`: disease catalogue and categories.
4. `surveillance`: reporting periods, disease reports, report review and revisions.
5. `analytics`: aggregation queries and dashboard services.
6. `early_warning`: rules, evaluation engine, alerts, alert history, investigations.
7. `notifications`: in-app and optional email notifications.
8. `reporting`: CSV/XLSX/PDF exports.
9. `audit`: immutable application-level audit events.
10. `core`: shared utilities, health checks, common mixins, configuration.

### Architecture flow
Browser → Django views/templates or DRF API → domain services → Django ORM → PostgreSQL  
Scheduled management command → early-warning service → alerts → notifications  
Dashboard/reporting services → authorized aggregate queries → charts/exports

Keep business rules in service modules, not directly inside templates or large view functions.

---

# 7. Database design

Use PostgreSQL. Django migrations are the source of truth for schema changes. Do not manually create tables in production.

## 7.1 Entity catalogue

### `accounts_user`
Use a custom Django user model from the first migration.
- `id`: UUID primary key (recommended) or Django BigAutoField; choose one consistently.
- `username`: unique.
- `email`: unique if required by login policy.
- `first_name`, `last_name`.
- `is_active`, `is_staff`, `is_superuser`.
- `created_at`, `updated_at`, `last_login`.

### `accounts_userprofile`
- `id`: UUID/BigAutoField PK.
- `user_id`: one-to-one FK to user.
- `phone`: optional; avoid unless needed.
- `role_code`: controlled role or Django Group membership (prefer Groups as authorization source).
- `district_id`: nullable FK to district for district-scoped users.
- `facility_id`: nullable FK to facility for facility reporters.
- `created_at`, `updated_at`.

### `locations_district`
- `id`: PK.
- `code`: unique stable code.
- `name`.
- `province`: default Punjab only if project scope is Punjab; otherwise general.
- `is_active`.
- timestamps.

### `locations_facility`
- `id`: PK.
- `code`: unique.
- `name`.
- `facility_type`: hospital/clinic/health unit/other controlled choice.
- `district_id`: FK to district, PROTECT.
- `address_text`: optional general address; avoid precise patient addresses.
- `is_active`.
- timestamps.

### `diseases_disease`
- `id`: PK.
- `code`: unique.
- `name`.
- `description`: optional.
- `category`: controlled or separate lookup.
- `is_active`.
- timestamps.

### `surveillance_reportingperiod`
- `id`: PK.
- `period_type`: DAILY/WEEKLY/MONTHLY.
- `start_date`, `end_date`.
- `label`.
- `is_closed`.
- Unique constraint on `(period_type, start_date, end_date)`.

### `surveillance_diseasereport`
Recommended default: aggregate report, not patient-level record.
- `id`: UUID/BigAutoField PK.
- `facility_id`: FK to facility, PROTECT.
- `disease_id`: FK to disease, PROTECT.
- `reporting_period_id`: FK to reporting period, PROTECT.
- `case_count`: non-negative integer.
- `suspected_count`: optional non-negative integer, only if approved.
- `confirmed_count`: optional non-negative integer, only if approved.
- `hospitalized_count`: optional non-negative integer, only if approved.
- `deaths_count`: optional non-negative integer, only if approved.
- `notes`: optional, bounded, no direct patient identifiers.
- `status`: DRAFT/SUBMITTED/APPROVED/REJECTED/RETURNED.
- `submitted_by_id`, `reviewed_by_id`: FK to user, nullable as appropriate.
- `submitted_at`, `reviewed_at`.
- `review_comment`.
- `version_number`: integer.
- `is_demo_data`: boolean.
- timestamps.
- Unique constraint for active/current report identity `(facility, disease, reporting_period)`; implement revisions separately rather than duplicate current rows.
- Check constraints for all counts >= 0 and logical count relationships only where definitions make them valid.

### `surveillance_reportrevision`
- `id`: PK.
- `report_id`: FK to disease report.
- `revision_number`.
- `previous_values`: JSON snapshot.
- `new_values`: JSON snapshot.
- `reason`.
- `changed_by_id`: FK to user.
- `created_at`.
- Unique `(report_id, revision_number)`.

### `early_warning_alertrule`
- `id`: PK.
- `name`, `description`.
- `disease_id`: nullable FK (null can mean all diseases only if explicitly supported).
- `geography_level`: DISTRICT/FACILITY.
- `district_id`: nullable FK; null means all districts if permitted.
- `facility_id`: nullable FK.
- `period_type`: DAILY/WEEKLY/MONTHLY.
- `comparison_method`: ABSOLUTE_THRESHOLD/PERCENT_INCREASE/BASELINE_MULTIPLIER.
- `absolute_threshold`: nullable decimal/integer.
- `percentage_threshold`: nullable decimal.
- `multiplier_threshold`: nullable decimal.
- `minimum_current_cases`: non-negative integer.
- `baseline_period_count`: positive integer.
- `severity`: LOW/MEDIUM/HIGH/CRITICAL.
- `is_active`, `effective_from`, `effective_to`.
- `version`.
- `created_by_id`, timestamps.
- Validate that fields required by selected comparison method are populated.

### `early_warning_alert`
- `id`: UUID/BigAutoField PK.
- `rule_id`: FK to alert rule, PROTECT.
- `rule_version_snapshot`: integer.
- `disease_id`: FK to disease, PROTECT.
- `district_id`: FK to district, PROTECT.
- `facility_id`: nullable FK.
- `period_start`, `period_end`.
- `observed_cases`: non-negative integer.
- `baseline_cases`: decimal, nullable when not applicable.
- `threshold_value`: decimal.
- `percentage_change`: decimal, nullable when baseline is zero/undefined.
- `severity`: LOW/MEDIUM/HIGH/CRITICAL snapshot.
- `status`: NEW/ACKNOWLEDGED/ASSIGNED/UNDER_INVESTIGATION/ESCALATED/RESOLVED/DISMISSED.
- `signal_summary`: explainable text.
- `evidence`: JSON containing calculation inputs and method version; no personal data.
- `assigned_to_id`: nullable FK to user.
- `generated_at`, `acknowledged_at`, `closed_at`.
- `resolution_summary`.
- `deduplication_key`: unique key for rule + disease + geography + period.
- timestamps.

### `early_warning_alertstatushistory`
- `id`: PK.
- `alert_id`: FK to alert.
- `from_status`, `to_status`.
- `changed_by_id`: FK to user.
- `comment`.
- `created_at`.

### `early_warning_investigation`
- `id`: PK.
- `alert_id`: FK to alert.
- `investigator_id`: FK to user.
- `finding`.
- `action_taken`.
- `outcome`: OPEN/CONFIRMED_SIGNAL/NOT_CONFIRMED/NEEDS_MORE_DATA.
- `started_at`, `completed_at`.
- timestamps.

### `notifications_notification`
- `id`: PK.
- `recipient_id`: FK to user.
- `alert_id`: nullable FK to alert.
- `title`, `message`.
- `notification_type`.
- `is_read`, `read_at`.
- `created_at`.

### `audit_auditevent`
- `id`: UUID/BigAutoField PK.
- `actor_id`: nullable FK to user (system events may have null actor).
- `action`: controlled string.
- `object_type`, `object_id`.
- `summary`.
- `metadata`: JSON, sanitized.
- `ip_address`: optional; collect only if justified and protect it.
- `created_at`.
- No ordinary update/delete UI. Restrict database permissions where feasible.

## 7.2 Relationship summary
- One district has many facilities.
- One district can be assigned to many users.
- One facility can be assigned to many users if multi-user facilities are supported.
- One facility has many disease reports.
- One disease has many disease reports.
- One reporting period has many disease reports.
- One disease can have many alert rules and alerts.
- One alert rule can generate many alerts.
- One alert has many status-history entries and investigations.
- One user can submit/review many reports.
- One user can receive many notifications.
- One user can create many audit events.

## 7.3 ER diagram (logical)
```mermaid
erDiagram
  USER ||--o| USER_PROFILE : has
  DISTRICT ||--o{ FACILITY : contains
  DISTRICT ||--o{ USER_PROFILE : scopes
  FACILITY ||--o{ USER_PROFILE : assigns
  FACILITY ||--o{ DISEASE_REPORT : submits
  DISEASE ||--o{ DISEASE_REPORT : classifies
  REPORTING_PERIOD ||--o{ DISEASE_REPORT : covers
  USER ||--o{ DISEASE_REPORT : submits
  USER ||--o{ DISEASE_REPORT : reviews
  DISEASE_REPORT ||--o{ REPORT_REVISION : revises
  DISEASE ||--o{ ALERT_RULE : monitored_by
  ALERT_RULE ||--o{ ALERT : triggers
  DISEASE ||--o{ ALERT : concerns
  DISTRICT ||--o{ ALERT : located_in
  ALERT ||--o{ ALERT_STATUS_HISTORY : tracks
  ALERT ||--o{ INVESTIGATION : investigated_by
  USER ||--o{ NOTIFICATION : receives
  ALERT ||--o{ NOTIFICATION : generates
  USER ||--o{ AUDIT_EVENT : performs
```

## 7.4 Indexes and constraints
Create indexes for:
- Disease report `(disease_id, reporting_period_id)`.
- Facility report `(facility_id, reporting_period_id)`.
- District filtering through facility relationship; consider denormalized district only if justified.
- Alert `(status, severity, generated_at)`.
- Alert `(district_id, disease_id, period_start)`.
- Notification `(recipient_id, is_read, created_at)`.
- Audit `(actor_id, created_at)` and `(object_type, object_id)`.
- Reporting period date range.

Use `PROTECT` for historical reference data, `CASCADE` only where deleting the parent should truly delete disposable child data, and `SET_NULL` for optional attribution where appropriate. Prefer deactivation to deletion.

---

# 8. Early-warning algorithm specification

## 8.1 Version 1: transparent threshold rules
The initial release should use an explainable rules engine. It should evaluate only approved reports and should be configurable by administrators.

Example rule:
- Disease: Dengue.
- Geography: District.
- Period: Weekly.
- Baseline: average of previous 4 comparable approved weeks.
- Minimum current cases: 10.
- Trigger: current count is at least 50% above baseline.
- Severity: HIGH.
- These values are demonstration defaults only, not official public-health thresholds.

Formula:
`baseline = sum(previous comparable approved period counts) / number_of_valid_baseline_periods`

`percentage_change = ((current_count - baseline) / baseline) * 100`, only when baseline > 0.

Trigger only if:
1. Current period is complete or meets the configured reporting cutoff.
2. Sufficient valid baseline periods exist.
3. Current count meets minimum current case count.
4. Configured rule condition is met.
5. No equivalent active alert already exists.

## 8.2 Edge cases
- Baseline = 0: do not divide by zero. Use an absolute threshold rule or a separately configured zero-baseline rule.
- Missing report: treat as missing, not zero.
- Incomplete reporting: suppress or downgrade signal according to documented rule; do not infer zero.
- Revised approved report: re-evaluate and record the recalculation; do not silently erase prior alert evidence.
- Duplicate evaluation: enforce a deduplication key and transaction-safe upsert.
- Small counts: use a minimum count floor.
- Seasonal patterns: later enhancement may compare with the same season/year rather than only recent periods.
- Multiple rules: retain rule ID and version on each alert.
- Late reports: record evaluation timestamp and data cutoff.

## 8.3 Evaluation pseudocode
```python
for rule in active_rules:
    current = get_approved_count(rule, current_period)
    baseline_values = get_previous_comparable_approved_counts(rule)

    if current is missing or baseline_values.count < rule.baseline_period_count:
        record_skipped_evaluation(rule, reason="insufficient_data")
        continue

    baseline = average(baseline_values)
    if current < rule.minimum_current_cases:
        continue

    triggered, evidence = evaluate_rule(rule, current, baseline)

    if triggered:
        alert = create_alert_idempotently(
            rule=rule,
            current=current,
            baseline=baseline,
            evidence=evidence
        )
        create_notifications_for_authorized_recipients(alert)
```

## 8.4 Statistical enhancement (optional, after MVP)
Only add a statistical method if it is required or approved. Potential extension: moving average, standard deviation/z-score, or CUSUM. Document assumptions, minimum data, false-positive limitations, and validation dataset. Do not claim epidemiological validity without qualified review.

---

# 9. Alert lifecycle and workflow

Allowed status transitions:
- NEW → ACKNOWLEDGED
- ACKNOWLEDGED → ASSIGNED
- ASSIGNED → UNDER_INVESTIGATION
- UNDER_INVESTIGATION → ESCALATED / RESOLVED / DISMISSED
- ESCALATED → UNDER_INVESTIGATION / RESOLVED / DISMISSED
- RESOLVED and DISMISSED are terminal for ordinary users; reopening requires elevated permission and an audit reason.

Every transition must:
- Check actor permission and district scope.
- Validate the transition.
- Require a reason for escalation, dismissal, and resolution.
- Write status history and audit event in the same database transaction.
- Notify relevant assignees where configured.

## 9.1 Reporting workflow
Draft → Submit → Validation → Review → Approved or Rejected/Returned → Aggregate → Evaluate rules → Generate alert if triggered.

## 9.2 Alert workflow
Signal detected → Alert created → In-app notification → Officer acknowledges → Assign investigator → Investigation notes/actions → Resolve, dismiss, or escalate → Close with rationale.

---

# 10. Application page map

## Public/authentication
- `/login/`
- `/logout/`
- `/password-reset/`
- `/access-denied/`

## Shared authenticated shell
- Role-aware sidebar and top navigation.
- Profile and password change.
- Notifications.
- Breadcrumbs.
- Global date-range controls where relevant.

## Super administrator
- `/admin-dashboard/`
- `/users/`, `/users/create/`, `/users/<id>/edit/`
- `/districts/`
- `/facilities/`
- `/diseases/`
- `/alert-rules/`
- `/reporting-periods/`
- `/audit-logs/`
- `/system-settings/`

## Facility reporter
- `/facility/dashboard/`
- `/reports/`
- `/reports/create/`
- `/reports/<id>/`
- `/reports/<id>/edit/`
- `/reports/<id>/submit/`
- `/reports/history/`

## District health officer
- `/district/dashboard/`
- `/district/reports/`
- `/alerts/`
- `/alerts/<id>/`
- `/alerts/<id>/acknowledge/`
- `/alerts/<id>/assign/`
- `/alerts/<id>/investigation/`
- `/alerts/<id>/resolve/`
- `/alerts/<id>/dismiss/`

## Central management / analyst
- `/central/dashboard/`
- `/analytics/disease-trends/`
- `/analytics/district-comparison/`
- `/analytics/reporting-completeness/`
- `/reports/export/`

Use server-side pagination, validated filters, permission-scoped querysets, and responsive Bootstrap layouts.

---

# 11. API design (if DRF is used)

Use `/api/v1/` and consistent JSON error responses. Do not expose endpoints that bypass HTML-view permissions.

Suggested endpoints:
- `POST /api/v1/auth/login/`
- `POST /api/v1/auth/logout/`
- `GET /api/v1/me/`
- `GET /api/v1/districts/`
- `GET /api/v1/facilities/`
- `GET /api/v1/diseases/`
- `GET /api/v1/reports/`
- `POST /api/v1/reports/`
- `GET /api/v1/reports/{id}/`
- `PATCH /api/v1/reports/{id}/`
- `POST /api/v1/reports/{id}/submit/`
- `POST /api/v1/reports/{id}/review/`
- `GET /api/v1/alerts/`
- `GET /api/v1/alerts/{id}/`
- `POST /api/v1/alerts/{id}/acknowledge/`
- `POST /api/v1/alerts/{id}/assign/`
- `POST /api/v1/alerts/{id}/investigations/`
- `POST /api/v1/alerts/{id}/transition/`
- `GET /api/v1/analytics/summary/`
- `GET /api/v1/analytics/trends/`
- `GET /api/v1/notifications/`
- `POST /api/v1/notifications/{id}/read/`

If a pure Django server-rendered application is selected, DRF can be postponed. Avoid maintaining two separate business-logic implementations.

---

# 12. Recommended repository and file structure

```text
disease-surveillance-platform/
├── README.md
├── LICENSE
├── .gitignore
├── .env.example
├── .env                         # local only; never commit
├── requirements/
│   ├── base.txt
│   ├── development.txt
│   └── production.txt
├── manage.py
├── config/
│   ├── __init__.py
│   ├── asgi.py
│   ├── wsgi.py
│   ├── urls.py
│   └── settings/
│       ├── __init__.py
│       ├── base.py
│       ├── development.py
│       └── production.py
├── apps/
│   ├── core/
│   ├── accounts/
│   ├── locations/
│   ├── diseases/
│   ├── surveillance/
│   ├── analytics/
│   ├── early_warning/
│   ├── notifications/
│   ├── reporting/
│   └── audit/
├── templates/
│   ├── base.html
│   ├── components/
│   ├── auth/
│   ├── admin/
│   ├── facility/
│   ├── district/
│   ├── central/
│   ├── reports/
│   └── alerts/
├── static/
│   ├── css/
│   ├── js/
│   ├── images/
│   └── vendor/
├── media/                       # local development only; not source-controlled
├── fixtures/                    # optional small reference fixtures
├── scripts/
│   ├── setup_dev.sh
│   └── setup_dev.ps1
├── docs/
│   ├── SRS.md
│   ├── ARCHITECTURE.md
│   ├── DATABASE.md
│   ├── ER_DIAGRAM.md
│   ├── WORKFLOWS.md
│   ├── API.md
│   ├── TEST_PLAN.md
│   ├── DEPLOYMENT.md
│   └── USER_MANUAL.md
└── tests/
    ├── factories/
    ├── unit/
    ├── integration/
    └── e2e/
```

Each Django app should contain, as appropriate:
```text
app_name/
├── __init__.py
├── admin.py
├── apps.py
├── models.py              # split into models/ package if it grows
├── forms.py
├── urls.py
├── views.py               # thin request/response layer
├── permissions.py
├── selectors.py           # read/query logic
├── services.py            # business operations
├── signals.py             # only when justified
├── tests/
│   ├── test_models.py
│   ├── test_services.py
│   ├── test_views.py
│   └── test_permissions.py
└── migrations/
    └── __init__.py
```

---

# 13. Environment configuration

Create `.env.example` with placeholders only:

```dotenv
DJANGO_SETTINGS_MODULE=config.settings.development
DJANGO_SECRET_KEY=replace-with-a-long-random-development-secret
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost

DB_NAME=disease_surveillance
DB_USER=postgres
DB_PASSWORD=replace-me
DB_HOST=127.0.0.1
DB_PORT=5432

TIME_ZONE=Asia/Karachi
LANGUAGE_CODE=en-us

EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
DEFAULT_FROM_EMAIL=no-reply@example.local

# Optional production settings
CSRF_TRUSTED_ORIGINS=
SECURE_SSL_REDIRECT=False
SESSION_COOKIE_SECURE=False
CSRF_COOKIE_SECURE=False

# Optional scheduled evaluation settings
ALERT_EVALUATION_ENABLED=True
```

Requirements:
- Load environment variables in settings.
- Fail safely when required production secrets are missing.
- Never commit `.env`.
- Provide `.env.example`.
- Use different development and production settings.
- Do not put credentials in README, fixtures, tests, or screenshots.

---

# 14. Migrations and seed data strategy

## 14.1 Migration order
1. Create project and custom user model before the first migration.
2. Create locations (district/facility) dependencies.
3. Create disease catalogue.
4. Create reporting periods and disease reports.
5. Create alert rules and alerts.
6. Create investigations, status history, notifications, and audit.
7. Add indexes, check constraints, and unique constraints.
8. Run `makemigrations` and inspect generated migrations.
9. Run `migrate` against an empty database.
10. Test migration from the previous schema.

Never edit an already-applied migration to change a deployed schema. Create a new migration.

## 14.2 Idempotent seed command
Implement a custom management command, e.g.:
`python manage.py seed_demo_data`

It must be safe to run multiple times and use `get_or_create`/`update_or_create` with stable codes. It should create:
- A small set of Punjab demonstration districts (or approved geography).
- Several fictional healthcare facilities.
- A small disease catalogue (e.g., Dengue, Malaria, Measles, Seasonal Influenza) subject to supervisor approval.
- Reporting periods.
- Configurable demo alert rules clearly marked as illustrative.
- Synthetic aggregate reports across enough periods to demonstrate trends.
- Demo users for each role only in development; force password change or document credentials clearly.
- At least one scenario that triggers an alert and one that does not.

Seed data must be synthetic, not copied from real patients. Clearly label it as demo data. Do not create production default accounts or known passwords.

## 14.3 Useful commands
```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements/development.txt
copy .env.example .env        # Windows
# cp .env.example .env        # macOS/Linux

python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py seed_demo_data
python manage.py createsuperuser
python manage.py runserver
```

PostgreSQL must be installed and running, or started through a local Docker Compose service if the developer chooses Docker. Docker is optional, not a hardware requirement.

---

# 15. Background evaluation and scheduling

MVP recommendation:
- Implement `python manage.py evaluate_alert_rules --period weekly`.
- Make the command safe to rerun.
- Add a documented Windows Task Scheduler or Linux cron example.
- Do not require Celery/Redis for the first working version.
- Later, if approved, add Celery + Redis for asynchronous notifications or larger workloads.

The evaluation command should:
1. Select eligible active rules.
2. Identify complete current reporting periods.
3. Aggregate approved reports.
4. Check baseline completeness.
5. Evaluate conditions.
6. Create or update no duplicate alerts.
7. Create notifications transactionally.
8. Log execution summary and failures.
9. Return a non-zero exit code on unexpected failure.

---

# 16. UI/UX requirements

- Professional public-health dashboard visual language.
- Responsive desktop, tablet, and mobile layouts.
- Clear role-specific navigation.
- Consistent spacing, typography, buttons, forms, badges, tables, and empty states.
- Avoid excessive animation and decorative elements.
- Use red/amber/green severity carefully, with text labels and icons so colour is not the only indicator.
- Every chart must have a title, period, legend, and empty-data state.
- Tables must support pagination, sorting where useful, search, and filters.
- Forms must show field-level validation and preserve safe entered values after validation errors.
- Destructive actions require confirmation.
- Alert details must prominently display the signal evidence and the statement that it is not a confirmed outbreak.
- Include loading, success, error, no-results, and permission-denied states.

Required key screens:
1. Login.
2. Role-specific dashboard.
3. User list/create/edit.
4. District list/create/edit.
5. Facility list/create/edit.
6. Disease catalogue.
7. Reporting-period management.
8. New disease report.
9. Report list/detail/review.
10. Alert-rule list/create/edit.
11. Alert inbox with filters.
12. Alert detail and evidence.
13. Investigation form/history.
14. Disease trends.
15. District comparison.
16. Notifications.
17. Audit log.
18. Export/report screen.
19. Profile/password.
20. Access denied / 404 / 500.

---

# 17. Security, privacy, and data governance

- Use Django's built-in authentication and password hashers.
- Enforce permissions server-side on every route, API, export, and object lookup.
- Prevent insecure direct object reference (IDOR) by scoping querysets.
- Use CSRF protection for session-authenticated forms.
- Escape user-generated content and avoid unsafe HTML rendering.
- Validate file uploads if any are introduced; avoid uploads in MVP unless necessary.
- Restrict admin access and protect superuser credentials.
- Use environment variables for secrets.
- Configure production HTTPS, secure cookies, allowed hosts, and trusted origins.
- Use database backups and document restore steps.
- Retain audit logs for sensitive operations.
- Do not log patient details, passwords, tokens, or secrets.
- Use synthetic demo data for screenshots and demonstrations.
- Define data retention and deletion policy with supervisor.
- Show a clear disclaimer: “This platform provides surveillance signals for review and is not a clinical diagnosis or official outbreak declaration.”

---

# 18. Testing strategy

## 18.1 Unit tests
- Count validation and constraints.
- Baseline calculation.
- Percentage increase calculation.
- Zero-baseline handling.
- Missing period handling.
- Minimum count rule.
- Threshold boundary conditions.
- Deduplication key.
- Alert state transitions.
- Permission checks.

## 18.2 Integration tests
- Reporter creates and submits report.
- Reviewer approves/rejects report.
- Approved report contributes to analytics.
- Rule evaluation creates alert when expected.
- Rule evaluation does not create alert when conditions fail.
- Re-running evaluation does not duplicate alert.
- Alert acknowledgement and assignment create history.
- Notification is created for authorized recipients.
- Exports respect district scope.

## 18.3 Security tests
- Facility reporter cannot read another facility's report.
- District officer cannot read another district's restricted records.
- Unauthenticated user cannot access protected pages.
- User cannot escalate privileges by editing request fields.
- Export endpoints enforce the same scope as dashboards.
- Audit logs cannot be modified by ordinary users.

## 18.4 Acceptance tests
- A new developer can set up the project using README instructions.
- Empty database migrates successfully.
- Seed command runs twice without duplicates.
- All role dashboards load.
- A complete synthetic outbreak-signal scenario can be demonstrated end-to-end.
- All critical tests pass.
- No secrets are committed.
- Project runs locally without external hardware.

---

# 19. Development phases and milestones

Use phase gates. Do not ask the coding agent to build everything in one unverified pass.

## Phase 0 — Requirements confirmation
Deliverables:
- Compare this blueprint with the official supervisor PDF.
- Resolve ambiguities: aggregate vs case-level, geography, diseases, algorithm, user roles, required reports.
- Create final SRS and scope baseline.
Exit gate: supervisor-required features mapped to FR IDs.

## Phase 1 — Repository and environment
Deliverables:
- Django project, settings split, environment loading.
- PostgreSQL connection.
- Requirements files, `.gitignore`, README.
- Health-check route.
Exit gate: app starts and `manage.py check` passes.

## Phase 2 — Data model and migrations
Deliverables:
- Custom user model.
- Locations, diseases, reporting periods, reports, rules, alerts, notifications, audit models.
- Constraints, indexes, admin registration.
- ER diagram and migration notes.
Exit gate: fresh database migrates cleanly.

## Phase 3 — Authentication and authorization
Deliverables:
- Login/logout/password reset.
- Groups and permissions.
- District/facility scoping.
- Role-aware navigation.
Exit gate: access-control tests pass.

## Phase 4 — Reference data and reporting
Deliverables:
- District/facility/disease CRUD.
- Reporting period management.
- Report create/edit/submit/review workflow.
- Validation and revision history.
Exit gate: reporter-to-approval workflow works.

## Phase 5 — Dashboards and analytics
Deliverables:
- Role-specific dashboards.
- Aggregation services.
- Trend charts and filters.
- Missing-vs-zero handling.
Exit gate: dashboard values match database test fixtures.

## Phase 6 — Early-warning engine
Deliverables:
- Configurable rules.
- Baseline service.
- Threshold evaluation.
- Idempotent alert generation.
- Evaluation command and logs.
Exit gate: positive, negative, edge-case, and repeat-run tests pass.

## Phase 7 — Alert response and notifications
Deliverables:
- Alert inbox/detail.
- Status transitions.
- Assignment and investigation.
- In-app notifications and optional email.
Exit gate: complete alert lifecycle is auditable.

## Phase 8 — Reports and audit
Deliverables:
- CSV/XLSX/PDF exports.
- Audit events.
- Permission-safe downloads.
Exit gate: exports match filtered and authorized data.

## Phase 9 — Quality assurance and hardening
Deliverables:
- Unit/integration/security tests.
- Responsive UI checks.
- Error handling and logging.
- Performance review and accessibility basics.
Exit gate: critical test suite passes; no known critical security defect.

## Phase 10 — Deployment and submission
Deliverables:
- Production settings.
- Deployment guide.
- Database backup/restore guide.
- User manual.
- Screenshots and demo scenario.
- Final report diagrams and test evidence.
Exit gate: reproducible demonstration and documentation complete.

---

# 20. Suggested project schedule

A practical schedule for a two-person group (adjust to the official CS619 calendar):

| Week | Work |
|---|---|
| 1 | Confirm official requirements, SRS, use cases, architecture |
| 2 | Database design, ERD, repository, environment |
| 3 | Authentication, roles, reference data |
| 4 | Disease reporting and review workflow |
| 5 | Dashboard and aggregation |
| 6 | Early-warning rules and tests |
| 7 | Alert lifecycle and notifications |
| 8 | Reports, exports, audit |
| 9 | Integration, security, responsive UI |
| 10 | User manual, final report, deployment, demo |

Do not use this as a university deadline promise; adapt it to the actual semester schedule and supervisor milestones.

---

# 21. Git workflow and coding standards

- `main`: stable, demonstrable code.
- `develop`: integration branch if the team needs it.
- `feature/<module-name>`: isolated work.
- Commit after each tested vertical slice.
- Never commit `.env`, local database files, secrets, or real patient data.
- Use migrations in version control.
- Keep business logic in services and read logic in selectors.
- Keep views thin.
- Use clear names and consistent formatting.
- Add tests for each business rule and permission boundary.
- Do not silently replace working architecture or dependencies.

---

# 22. Definition of Done

A feature is complete only when:
1. It meets its requirement ID.
2. Backend validation and authorization exist.
3. UI states are implemented.
4. Database migrations are included if needed.
5. Tests cover normal and failure cases.
6. Audit events exist for sensitive actions.
7. Documentation is updated.
8. The feature works with seeded data.
9. No secrets or sensitive sample data are included.
10. The feature is demonstrated end-to-end.

---

# 23. Demo scenario for final evaluation

1. Log in as Super Administrator.
2. Show districts, facilities, diseases, users, and an illustrative alert rule.
3. Log in as Facility Reporter.
4. Submit approved synthetic weekly Dengue reports for several prior periods and a current period.
5. Log in as District Health Officer.
6. Run the evaluation command or use the approved scheduled trigger.
7. Show the generated signal with current count, baseline, threshold, and rule version.
8. Acknowledge and assign the alert.
9. Add investigation notes.
10. Resolve or dismiss it with a rationale.
11. Show alert history, notification, dashboard trend, and exported report.
12. Explain that this is a surveillance signal, not a confirmed outbreak.

---

# 24. Risks and mitigations

| Risk | Mitigation |
|---|---|
| Official scope differs from proposed plan | Review supervisor PDF before coding; map requirements |
| No reliable real dataset | Use clearly labelled synthetic data for development; seek approved data |
| False alerts | Configurable thresholds, minimum counts, baseline requirements, human review |
| Missing reports mistaken for zero | Explicit missing-data state and completeness indicators |
| Privacy exposure | Aggregate-first data model, scoped access, safe exports |
| Duplicate alerts | Unique deduplication key and idempotent evaluation |
| Overly large scope | Deliver MVP phases first; optional features only after approval |
| Environment setup failure | Pin dependencies, `.env.example`, setup scripts, README |
| AI agent makes unreviewed changes | Small tasks, phase gates, tests, code review, Git commits |

---

# 25. MVP versus optional enhancements

## Must-have MVP
- Authentication and roles.
- Districts, facilities, diseases.
- Aggregate disease reports and review workflow.
- Dashboard and basic charts.
- Configurable rule-based early warnings.
- Alert inbox and lifecycle.
- In-app notifications.
- Basic PDF/Excel/CSV exports.
- Audit trail.
- Seed data and tests.

## Optional only after MVP
- Leaflet district map.
- Email alerts.
- Advanced statistical detection.
- Reporting completeness heatmap.
- Celery/Redis background processing.
- REST API for external integrations.
- Multilingual interface.
- Advanced forecasting (only if approved and validated).

---

# 26. Final implementation instruction

The AI coding agent must not generate the entire application in one unreviewed operation. It must:
1. Inspect the existing repository before changing files.
2. Read this blueprint and create a requirement-to-module traceability matrix.
3. Identify any conflict with the official supervisor specification supplied by the student.
4. Create documentation and architecture files first.
5. Implement one phase at a time.
6. Run migrations and tests after each relevant phase.
7. Report changed files, commands run, test results, and known issues.
8. Never claim a test passed unless it was actually executed.
9. Stop and ask when a material requirement is ambiguous; do not invent university requirements.
10. Preserve working code and avoid unnecessary rewrites.
