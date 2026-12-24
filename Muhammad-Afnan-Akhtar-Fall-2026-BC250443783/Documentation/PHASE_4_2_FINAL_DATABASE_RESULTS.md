# PHASE 4.2 — Final Database Query Verification Results

**Database Engine:** PostgreSQL 16 (via `django.db.backends.postgresql` / `psycopg2-binary`)  
**Configured Database:** `early_warnings` on `127.0.0.1:5432`  
**Django ORM Environment:** Python 3.12, Django 6.1.3  
**Execution Timestamp:** 2026-11-08

---

## 1. Baseline Counts (Before Seeding, With Sentinel Record)

| Model Name | Table Name | Total Count | Demo Count | Sentinel / Unrelated Count |
|---|---|---|---|---|
| `accounts.User` | `accounts_user` | 1 | 0 | 1 (`sentinel_admin`) |
| `locations.District` | `locations_district` | 1 | 0 | 1 (`SENTINEL_D99`) |
| `locations.Facility` | `locations_facility` | 0 | 0 | 0 |
| `diseases.Disease` | `diseases_disease` | 0 | 0 | 0 |
| `reporting.ReportingPeriod` | `reporting_reportingperiod` | 0 | 0 | 0 |
| `reporting.DiseaseReport` | `reporting_diseasereport` | 0 | 0 | 0 |
| `early_warning.AlertRule` | `early_warning_alertrule` | 0 | 0 | 0 |
| `early_warning.Alert` | `early_warning_alert` | 0 | 0 | 0 |
| `notifications.Notification` | `notifications_notification` | 0 | 0 | 0 |

---

## 2. Seed Counts (After Seeding Run 1 and Run 2)

| Model Name | Total DB Count | Filtered Demo Count | Filtered Sentinel Count | Verified Match |
|---|---|---|---|---|
| `accounts.User` | 5 | 4 (`demo_*`) | 1 (`sentinel_admin`) | **PASS** |
| `locations.District` | 6 | 5 (`DEMO_D01`–`DEMO_D05`) | 1 (`SENTINEL_D99`) | **PASS** |
| `locations.Facility` | 15 | 15 (3 per demo district) | 0 | **PASS** |
| `diseases.Disease` | 5 | 5 (`FLU`, `COVID19`, `MEASLES`, `MALARIA`, `DENGUE`) | 0 | **PASS** |
| `reporting.ReportingPeriod` | 4 | 4 (Jan, Feb, Mar, Apr 2023) | 0 | **PASS** |
| `reporting.DiseaseReport` | 300 | 300 (5 diseases $\times$ 4 periods $\times$ 15 facilities) | 0 | **PASS** |
| `early_warning.AlertRule` | 2 | 2 (COVID-19 Absolute, Flu % Increase) | 0 | **PASS** |
| `early_warning.Alert` | 2 | 2 (COVID-19 in D02, Flu in D01) | 0 | **PASS** |
| `notifications.Notification` | 8 | 8 (4 recipients $\times$ 2 alerts) | 0 | **PASS** |

*Note on second execution:* Re-running `seed_demo_data` produced identical counts (0 new rows created).

---

## 3. Exact District-Level Aggregation Results

All disease reports have status `APPROVED` and are aggregated per district:

$$\text{District Observed Cases} = \sum_{\text{facility} \in \text{district}} \text{case\_count}$$

### A. COVID-19 Aggregation for March 2023

| District Code | Facility Breakdown | Aggregated Total Cases | Rule Threshold | Triggered? |
|---|---|---|---|---|
| `DEMO_D01` | F1: 5, F2: 5, F3: 5 | 15 | 120 | No |
| **`DEMO_D02`** | **F1: 43, F2: 43, F3: 44** | **130** | **120** | **YES** |
| `DEMO_D03` | F1: 5, F2: 5, F3: 5 | 15 | 120 | No |
| `DEMO_D04` | F1: 5, F2: 5, F3: 5 | 15 | 120 | No |
| `DEMO_D05` | F1: 5, F2: 5, F3: 5 | 15 | 120 | No |

### B. Influenza Aggregation for District `DEMO_D01`

| Reporting Period | Facility Breakdown | District Total | Role in Calculation |
|---|---|---|---|
| January 2023 | F1: 10, F2: 10, F3: 10 | **30** | Comparison Period 1 |
| February 2023 | F1: 13, F2: 13, F3: 14 | **40** | Comparison Period 2 |
| **March 2023** | **F1: 23, F2: 23, F3: 24** | **70** | **Current Evaluated Period** |
| April 2023 | F1: 5, F2: 5, F3: 5 | 15 | Non-trigger period |

$$\text{Baseline} = \frac{30 + 40}{2} = 35$$

$$\text{Percentage Increase} = \frac{70 - 35}{35} \times 100 = 100.00\%$$

Threshold requirement is $\ge 100.00\%$ over a 2-period baseline. The rule triggers with **observed = 70**, **baseline = 35**, and **percentage_increase = 100.00%**.

---

## 4. Alert Verification

| Alert ID | Rule Name | District | Disease | Period | Observed | Baseline | % Increase | Severity | Status |
|---|---|---|---|---|---|---|---|---|---|
| `c8a9d530` | Influenza % Increase | `DEMO_D01` | `FLU` | March 2023 | 70 | 35 | 100.00% | MEDIUM | OPEN |
| `0cb5cb7e` | COVID-19 Absolute Threshold | `DEMO_D02` | `COVID19` | March 2023 | 130 | NULL | NULL | HIGH | OPEN |

---

## 5. Notification Recipients Verification

Notifications generated per alert:

### Alert 1 (`c8a9d530` — Influenza in `DEMO_D01`):
1. `demo_superadmin` (Role: `SUPER_ADMIN`)
2. `demo_central_analyst` (Role: `CENTRAL_ANALYST`)
3. `sentinel_admin` (Role: `SUPER_ADMIN` — Unrelated system administrator)
4. `demo_district_officer_D01` (Role: `DISTRICT_OFFICER` for `DEMO_D01`)

### Alert 2 (`0cb5cb7e` — COVID-19 in `DEMO_D02`):
1. `demo_superadmin` (Role: `SUPER_ADMIN`)
2. `demo_central_analyst` (Role: `CENTRAL_ANALYST`)
3. `sentinel_admin` (Role: `SUPER_ADMIN` — Unrelated system administrator)
4. `demo_district_officer_D02` (Role: `DISTRICT_OFFICER` for `DEMO_D02`)

*Total notifications:* 8. Recipient filtering correctly distinguished District Officer D01 from D02.

---

## 6. Post-Cleanup Verification Counts (`--clear-demo`)

```powershell
python manage.py seed_demo_data --clear-demo
```

| Model Name | Count After Cleanup | Pre-Seed Baseline | Delta | Preservation Status |
|---|---|---|---|---|
| `accounts.User` | 1 | 1 | 0 | `sentinel_admin` preserved |
| `locations.District` | 1 | 1 | 0 | `SENTINEL_D99` preserved |
| `locations.Facility` | 0 | 0 | 0 | All demo deleted |
| `diseases.Disease` | 0 | 0 | 0 | All demo deleted |
| `reporting.ReportingPeriod` | 0 | 0 | 0 | All demo deleted |
| `reporting.DiseaseReport` | 0 | 0 | 0 | All demo deleted |
| `early_warning.AlertRule` | 0 | 0 | 0 | All demo deleted |
| `early_warning.Alert` | 0 | 0 | 0 | All demo deleted |
| `notifications.Notification` | 0 | 0 | 0 | All demo deleted |
