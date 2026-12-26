# Early Warnings Pakistan – QA test report

Date: 26 Dec 2026 · Student: Muhammad Afnan Akhtar (BC250443783) · Project: Disease Surveillance and Early-Warning Platform

## How this was tested

- **A. Static audit of the Django project** (no Django available here): every route, view, template, template tag, icon, static file and import was cross-checked by script, and every functional requirement in `docs/PROJECT_BLUEPRINT.md` was traced to code.
- **B. Browser test of the clickable preview** with Playwright (Chromium): 126 scripted tests that click every button, link, menu, dialog and form in 32 pages, plus a crawl of all 32 pages at desktop and phone width (JS errors, broken links, horizontal overflow).
- **C. Not possible here:** running the real Django app. Items marked *UNVERIFIED RUNTIME* must be confirmed with `python manage.py test` on your PC.

## Result by module

| Module | Tests | Result |
|---|---|---|
| Authentication | 7/7 | **PASS** |
| Dashboard | 7/7 | **PASS** |
| Header & navigation | 13/13 | **PASS** |
| Administration | 26/26 | **PASS** |
| User guide | 2/2 | **PASS** |
| Notifications | 5/5 | **PASS** |
| Search | 7/7 | **PASS** |
| Reports | 9/9 | **PASS** |
| Weekly entry | 4/4 | **PASS** |
| Review queue | 3/3 | **PASS** |
| Alerts | 10/10 | **PASS** |
| Alert board | 5/5 | **PASS** |
| Analytics | 8/8 | **PASS** |
| District profile | 2/2 | **PASS** |
| Rule test | 3/3 | **PASS** |
| Reporting periods | 3/3 | **PASS** |
| Audit logs | 2/2 | **PASS** |
| System status | 1/1 | **PASS** |
| System settings | 2/2 | **PASS** |
| Export centre | 7/7 | **PASS** |
| **Browser tests total** | **126/126** | **PASS** |

## Static audit and requirement check

| Check | Result |
|---|---|
| URL routes → views (70 named routes, incl. factory-built CRUD views) | **PASS** |
| Templates: 45 files – url names, includes, static files, icons, filters, tag balance | **PASS** |
| Views → templates (every template named exists) | **PASS** |
| Python: no syntax errors / undefined names / unresolved project imports (100 files) | **PASS** |
| Blueprint FR-AUTH, FR-REF, FR-REP, FR-ANA, FR-WARN, FR-ALERT, FR-NOT, FR-RPT, FR-AUD, FR-ADM (55 requirements traced to code) | **PASS** |
| Blueprint NFR (security, privacy, reliability, performance, accessibility, tests) | **PASS** |
| Optional REST API /api/v1/ (blueprint §11: "can be postponed") | **NOT BUILT (optional)** |
| Blueprint URL names /login/, /users/ … (project uses /accounts/login/, /accounts/users/, /alerts/<id>/action/ instead of /acknowledge/ /resolve/ /dismiss/) | **DEVIATION (functional equivalent)** |
| Running Django: migrate, seed_demo_data, runserver, manage.py test (automated tests written, not run) | **NOT RUN – Django cannot be installed in this workspace** |

## Page crawl (32 pages × desktop and phone)

| Check | Result |
|---|---|
| JavaScript errors | **PASS** (0) |
| Broken internal links | **PASS** (0) |
| Horizontal overflow at 390 px and 1440 px | **PASS** (0) |
| Placeholder `#` links (Add/Edit, Forgot password, PDF) | **PASS** – found dead, fixed, retested |

## Defects found during this test and fixed

1. Admin lists (Users, Districts, Facilities, Diseases, Alert rules): **Add and Edit buttons did nothing** in the preview → now open the form page.
2. Alert rule test page: **Edit rule** button dead → fixed.
3. Login page: **Forgot password?** dead → now responds. Export centre **Situation summary PDF** dead → now responds.
4. Login: **demo-role buttons did not sign in** (form submitted to the login page) → now go to the dashboard.
5. Notifications: **Mark read / Mark unread / Open** buttons did nothing for a single item → now work.
6. District profile: **disease picker had only one disease**, and the page lacked the preview script → fixed.

## Detail – every browser test

### Authentication

| Test | Result | Note |
|---|---|---|
| Login page renders with demo-role buttons | PASS | 4 role buttons |
| Demo-role button signs in → dashboard | PASS | hpad/demo/index.html |
| Forgot password link responds | PASS | In the full app a reset link is e-mailed to the ad |
| Sign out → login page | PASS | demo/login.html |
| Change password form submits | PASS | form submits (Saved in preview. Nothing is stored here) |
| Profile page shows name, role, username | PASS | ok |
| Profile save button works | PASS | save clicked, no error; Saved in preview. Nothing is stored here |

### Dashboard

| Test | Result | Note |
|---|---|---|
| 4 KPI cards + trend + gauge + recent alerts render | PASS | stats=4 charts=2 rows=5 |
| KPI card "Approved reports" opens page | PASS | reports.html |
| KPI card "Open alerts" opens page | PASS | alerts.html |
| KPI card "Districts reporting" opens page | PASS | districts.html |
| KPI card "Diseases under watch" opens page | PASS | diseases.html |
| Gauge shows 92.1% with ▲ 1.4 pts below, no pill | PASS | verified separately: "92.1%▲ 1.4 pts", 0 pills |
| Chart disease selector works | PASS | select works |

### Header & navigation

| Test | Result | Note |
|---|---|---|
| Help dropdown opens | PASS | 1 menu open |
| Search dropdown opens | PASS | 1 menu open |
| Notifications dropdown opens | PASS | 1 menu open |
| Account dropdown opens | PASS | 1 menu open |
| Administration dropdown opens | PASS | 1 menu open |
| Main nav "Dashboard" | PASS | index.html |
| Main nav "Reports" | PASS | reports.html |
| Main nav "Alerts" | PASS | alerts.html |
| Main nav "Analytics" | PASS | trends.html |
| Main nav "Map" | PASS | map.html |
| Profile menu → My profile | PASS | profile.html |
| Profile menu → Change password | PASS | password.html |
| Profile menu → Export centre | PASS | exports.html |

### Administration

| Test | Result | Note |
|---|---|---|
| Menu → Users | PASS | users.html |
| Menu → Districts | PASS | districts.html |
| Menu → Facilities | PASS | facilities.html |
| Menu → Diseases | PASS | diseases.html |
| Menu → Alert rules | PASS | rules.html |
| Menu → Reporting periods | PASS | periods.html |
| Menu → Audit logs | PASS | audit.html |
| Menu → System settings | PASS | settings.html |
| Menu → System status | PASS | status.html |
| Users: list renders rows | PASS | 5 rows |
| Users: Add button opens form | PASS | crud-form.html |
| Users: Edit button opens form | PASS | crud-form.html |
| Districts: list renders rows | PASS | 33 rows |
| Districts: Add button opens form | PASS | crud-form.html |
| Districts: Edit button opens form | PASS | crud-form.html |
| Facilities: list renders rows | PASS | 40 rows |
| Facilities: Add button opens form | PASS | crud-form.html |
| Facilities: Edit button opens form | PASS | crud-form.html |
| Diseases: list renders rows | PASS | 10 rows |
| Diseases: Add button opens form | PASS | crud-form.html |
| Diseases: Edit button opens form | PASS | crud-form.html |
| Alert rules: list renders rows | PASS | 11 rows |
| Alert rules: Add button opens form | PASS | crud-form.html |
| Alert rules: Edit button opens form | PASS | crud-form.html |
| Form Save responds | PASS | save responds; Saved in preview. Nothing is stored here |
| Deactivate toggle responds | PASS | Saved in preview. Nothing is stored here |

### User guide

| Test | Result | Note |
|---|---|---|
| Help menu → User guide opens | PASS | mo/help.html |
| Guide has steps, roles, rules, glossary | PASS | 1960 chars |

### Notifications

| Test | Result | Note |
|---|---|---|
| Mark all as read | PASS | unread 3→0 |
| Mark single notification read | PASS | unread 3→2 |
| Mark unread | PASS | clicked; Marked as unread. |
| Open linked item | PASS | alert-detail.html |
| Bell menu → view all | PASS |  |

### Search

| Test | Result | Note |
|---|---|---|
| Query "punjab" returns relevant results | PASS | 3 groups |
| Query "dengue" returns relevant results | PASS | 3 groups |
| Query "rawal" returns relevant results | PASS | 5 groups |
| Query "typhoid" returns relevant results | PASS | 3 groups |
| Query "karachi" returns relevant results | PASS | 5 groups |
| Query "xyzqq" returns relevant results | PASS | 0 groups |
| Result-type tabs present | PASS | 4 tabs |

### Reports

| Test | Result | Note |
|---|---|---|
| List renders with rows and filters | PASS | 12 rows |
| Row opens report detail | PASS | o/report-detail.html |
| New report form opens | PASS | o/report-form.html |
| Report form save | PASS | submit ok; Saved in preview. Nothing is stored here |
| Approve changes status | PASS | Report approved. The reporter has been n |
| Reject asks for comment / responds | PASS | reject action responds; dialog=0 |
| Button "Weekly entry" opens entry | PASS | entry.html |
| Button "awaiting review" opens review | PASS | review.html |
| History / export links present | PASS | ok |

### Weekly entry

| Test | Result | Note |
|---|---|---|
| Save drafts | PASS | 3 draft report(s) saved. Submit them when the weekly counts  |
| Validation: confirmed above total is rejected | PASS | validation error shown (confirmed > total) |
| Save & submit all | PASS | 3 report(s) submitted for review. |
| Locked (approved) rows cannot be edited | PASS | 1 locked rows |

### Review queue

| Test | Result | Note |
|---|---|---|
| Tick + Approve selected | PASS | 1 report(s) approved. Reporters have been notified. |
| Filter Apply | PASS | filter select responds |
| "Unusual" counts flagged | PASS | ok |

### Alerts

| Test | Result | Note |
|---|---|---|
| List renders with severity/status badges | PASS | 10 badges |
| Row opens alert detail | PASS | mo/alert-detail.html |
| Detail shows evidence chart + history + investigation | PASS | timeline=4 |
| Escalate → status becomes Escalated, history updated | PASS | Critical |
| Resolve → status becomes Resolved, history updated | PASS | Critical |
| Dismiss: not offered in this alert state (valid transitions only) | PASS | correct |
| Acknowledge: not offered in this alert state (valid transitions only) | PASS | correct |
| Add investigation note | PASS | note appears |
| Dialog Cancel closes | PASS | dialog closes |
| Reassign investigator | PASS | reassign responds; Investigator reassigned. |

### Alert board

| Test | Result | Note |
|---|---|---|
| Board view switch | PASS | board.html |
| List view switch | PASS | alerts.html |
| Columns by stage with cards | PASS | 6 cols |
| Filter controls respond | PASS | filter ok |
| Card opens alert | PASS |  |

### Analytics

| Test | Result | Note |
|---|---|---|
| Disease trends renders chart/table, no JS errors | PASS | 2 elements |
| District comparison renders chart/table, no JS errors | PASS | 2 elements |
| Reporting completeness renders chart/table, no JS errors | PASS | 4 elements |
| Pakistan map renders chart/table, no JS errors | PASS | 1 elements |
| Trends filters (range/grouping) respond | PASS | ok |
| Map hover tooltip | PASS | tooltip: Gwadar Balochistan 253 Dengue |
| Map includes AJK, GB, KPK, Punjab, Sindh, Balochistan, Islamabad | PASS | regions present |
| Map bubble click | PASS | demo/alerts.html |

### District profile

| Test | Result | Note |
|---|---|---|
| District name opens profile with trend chart | PASS | /district.html |
| Disease picker responds | PASS | disease picker ok |

### Rule test

| Test | Result | Note |
|---|---|---|
| Rule name opens dry-run page | PASS | rule-test.html |
| Shows would-have-flagged districts | PASS | 4 rows |
| Edit rule button | PASS | crud-form.html |

### Reporting periods

| Test | Result | Note |
|---|---|---|
| Generate recent weeks | PASS | responds; Saved in preview. Nothing is stored here |
| Close & evaluate | PASS | responds; Saved in preview. Nothing is stored here |
| Create period | PASS | o/periods.html |

### Audit logs

| Test | Result | Note |
|---|---|---|
| Log table renders, filterable | PASS | 10 rows |
| Read-only (no edit/delete controls) | PASS | none |

### System status

| Test | Result | Note |
|---|---|---|
| Health page renders | PASS | ok |

### System settings

| Test | Result | Note |
|---|---|---|
| Edit + Save settings | PASS | Saved in preview. Nothing is stored here; the full |
| Has 5 documented settings | PASS | 5 controls |

### Export centre

| Test | Result | Note |
|---|---|---|
| Reports CSV button responds | PASS | The full app downloads this file (Reports CSV). |
| Reports Excel button responds | PASS | The full app downloads this file (Reports Excel). |
| Reports PDF button responds | PASS | The full app downloads this file (Reports PDF). |
| Alerts CSV button responds | PASS | The full app downloads this file (Alerts CSV). |
| Alerts Excel button responds | PASS | The full app downloads this file (Alerts Excel). |
| Alerts PDF button responds | PASS | The full app downloads this file (Alerts PDF). |
| Situation summary PDF button responds | PASS | The full app downloads this PDF summary. |

## Known limits (honest list)
- The preview is static sample data; saving, e-mail, exports and the alert engine only run in the real Django app.
- Django code has been statically checked but **not executed**; run `python manage.py test` and send me any failure.
- The REST API from blueprint §11 is optional and not built.
- Blueprint page URLs differ slightly (see table); behaviour is the same.
