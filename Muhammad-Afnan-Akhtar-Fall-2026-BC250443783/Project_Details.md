# Project Details: Disease Surveillance and Early-Warning Platform – Early Warnings

- **Project Name:** Disease Surveillance and Early-Warning Platform – Early Warnings
- **Student Name:** Muhammad Afnan Akhtar
- **Student ID:** BC250443783
- **Group ID:** F26PROJECTFF756
- **Supervisor:** Dr. Mushtaq Hussain
- **Course:** CS619 Final Year Project, Fall 2026
- **Category:** Water-Borne Diseases Surveillance and Public Health Early-Warning

---

## 1. Project Objectives and Scope

The platform focuses on early detection of water-borne disease outbreaks (e.g., Typhoid, Malaria, Cholera, Gastroenteritis) by systematically collecting surveillance data from clinical facilities across districts and applying automated, threshold-based early warning rules.

### Core Objectives:
1. Provide health care facilities with an intuitive interface to report disease cases per reporting period.
2. Automate aggregation by disease, facility, district, and epidemiologic week.
3. Automatically trigger alert notifications when current caseloads exceed calculated baseline thresholds or standard deviations.
4. Support investigative workflows for epidemiologists and public health officers with full audit trails.
5. Present dashboards and visualizations to decision-makers.

---

## 2. Methodology & Technologies

- **Backend:** Python 3.12+, Django 5.x modular monolith with clean domain separation.
- **Data Model:** Normalized relational schema covering districts, facilities, disease registries, reporting periods, case reports, alert rules, generated alerts, and audit logs.
- **Evaluation Engine:** Deterministic rule engine calculating dynamic thresholds against historical rolling windows.
- **Frontend:** Django templates with a custom glass-style design system (CSS variables, Plus Jakarta Sans), vanilla JavaScript and a hand-written SVG chart and map library (no external chart framework). Responsive down to phone width.
- **Testing:** Unit and integration tests with deterministic synthetic data seeding.

---

## 3. Implementation Status (updated December 2026)

- [x] SRS, system architecture and UI/UX specification (see `Documentation/`)
- [x] Django modules: `accounts`, `locations`, `diseases`, `surveillance`, `early_warning`, `analytics`, `notifications`, `audit`, `reporting`, `core`
- [x] Four roles (Super Admin, Central Analyst, District Officer, Facility Reporter) with district and facility scoping on every query, export and chart
- [x] Report workflow: Draft, Submitted, Approved, Rejected, Returned, with revision history
- [x] Rule-based early-warning engine (absolute, percentage and baseline-multiplier rules; approved reports only; idempotent; stored evidence)
- [x] Alert workflow: New, Acknowledged, Assigned, Under investigation, Escalated, Resolved, Dismissed, with required reasons and history
- [x] Analytics: dashboard, trends, district comparison, reporting completeness, Pakistan map (20 zones including Gilgit-Baltistan and AJ&K)
- [x] In-app notifications, append-only audit log, CSV / Excel / PDF exports
- [x] Pakistan seed data: 7 regions, 32 districts, 10 notifiable diseases, synthetic weekly reports with injected outbreaks
- [x] Weekly entry (all diseases for one facility in one screen), review queue with bulk approve and "unusual count" flags, district profile pages, alert board, alert-rule dry run, system settings, global search across districts, facilities, diseases, alerts, reports and users, and an in-app user guide
- [x] Responsive layout checked from 320 px to 1920 px; QA report with pass/fail per module in `Source-Code/docs/QA_TEST_REPORT.md` (126 browser tests of the clickable preview passed; the Django app itself has not been run by the author of the report)
- [x] Automated tests written (`apps/core/tests.py`: engine, workflow, scoping, page smoke tests, exports). Run `python manage.py test`.

## 4. Pakistan Context

Provinces and regions: Punjab, Sindh, Khyber Pakhtunkhwa, Balochistan, Islamabad Capital Territory, Azad Jammu & Kashmir and Gilgit-Baltistan. The disease catalogue covers dengue, malaria, typhoid, acute watery diarrhoea, measles, AFP (polio), CCHF, influenza-like illness, hepatitis E and cutaneous leishmaniasis. All demo figures are synthetic.

## 5. How to Run

```bash
cd Source-Code
pip install -r requirements.txt
cp .env.example .env
python manage.py makemigrations core accounts locations diseases surveillance early_warning notifications audit
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

Demo logins (password `Demo@12345`): `admin`, `central`, `do_rawalpindi`, `rep_rawalpindi`. Screenshots are in `Screenshots/` and were captured from a static preview with sample data.
