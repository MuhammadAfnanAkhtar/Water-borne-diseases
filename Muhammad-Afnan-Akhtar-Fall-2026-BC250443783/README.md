# Disease Surveillance and Early-Warning Platform – Early Warnings (Pakistan)

**Course:** CS619 Final Year Project  
**Semester:** Fall 2026  
**Student Name:** Muhammad Afnan Akhtar  
**Student ID:** BC250443783  
**Group ID:** F26PROJECTFF756  
**Supervisor:** Dr. Mushtaq Hussain  
**Department:** Computer Science, Virtual University of Pakistan  

---

## 1. Project Overview

The **Disease Surveillance and Early-Warning Platform (DSEWP)** is a role-based public-health web application for Pakistan. Health facilities report weekly disease counts, district officers review them, a rule-based engine raises early-warning alerts, and national analysts follow trends on a map. Alerts are signals for human review, not confirmed outbreaks, and no patient-identifiable data is stored.

### Key Objectives
- **Structured case reporting** from registered facilities across districts, by disease and epidemiological week.
- **Review workflow** (Draft, Submitted, Approved, Rejected, Returned) with revision history.
- **Early-warning engine** that compares approved reports with a baseline using absolute, percentage and multiplier rules, with stored evidence for every alert.
- **Alert workflow** (New, Acknowledged, Assigned, Under investigation, Escalated, Resolved, Dismissed) with required reasons and a full history.
- **Analytics:** dashboard, trends, district comparison, reporting completeness and a Pakistan map covering all provinces, Gilgit-Baltistan and AJ&K.
- **Governance:** four roles with district and facility scoping, in-app notifications, an append-only audit log, and CSV, Excel and PDF exports.

---

## 2. Technology Stack

- **Backend:** Python 3.12+, Django 5.2
- **Database:** SQLite for development, PostgreSQL optional (`DB_ENGINE=postgres` in `.env`)
- **Frontend:** Django templates, custom glass-style CSS design system, vanilla JavaScript, hand-written SVG charts and map
- **Exports:** openpyxl (Excel), reportlab (PDF)
- **Testing:** Django test framework (`apps/core/tests.py`)

---

## 3. Directory Structure

```text
Muhammad-Afnan-Akhtar-Fall-2026-BC250443783/
├── README.md
├── Project_Details.md
├── Documentation/
│   ├── SRS/                  # Software Requirements Specification and blueprint
│   ├── Complete-Design/      # UI/UX specification and design system
│   └── Diagrams/
├── Source-Code/
│   ├── apps/
│   │   ├── accounts/         # users, login, profile, roles
│   │   ├── locations/        # provinces, districts, facilities
│   │   ├── diseases/         # disease catalogue
│   │   ├── surveillance/     # reporting periods, reports, review workflow
│   │   ├── early_warning/    # rules, alerts, engine, workflow, investigations
│   │   ├── analytics/        # dashboard queries, trends, map
│   │   ├── notifications/    # in-app notifications
│   │   ├── audit/            # immutable audit trail
│   │   ├── reporting/        # exports
│   │   └── core/             # shared helpers, permissions, demo data
│   ├── config/               # settings (base, development, production), urls
│   ├── static/               # CSS, JavaScript, chart library, Pakistan map
│   ├── templates/
│   ├── manage.py
│   ├── requirements.txt
│   └── .env.example
├── Database/
├── Dataset/
└── Screenshots/
```

---

## 4. Installation and Setup

```bash
cd Muhammad-Afnan-Akhtar-Fall-2026-BC250443783/Source-Code
python -m venv .venv
source .venv/bin/activate          # Windows: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env               # Windows: copy .env.example .env
python manage.py makemigrations core accounts locations diseases surveillance early_warning notifications audit
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

Open http://127.0.0.1:8000. The login page has one-click demo buttons. Password for every demo user: `Demo@12345`.

| Username | Role |
|---|---|
| `admin` | Super Admin |
| `central` | Central Analyst |
| `do_rawalpindi` | District Officer |
| `rep_rawalpindi` | Facility Reporter |

`python manage.py seed_demo_data --reset` rebuilds the demo data. `python manage.py generate_alerts` re-runs the alert engine.

---

## 5. Tests and Checks

```bash
python manage.py check
python manage.py test
```

---

## 6. Demonstration Data Notice

All seeded figures are synthetic and for training only. Alerts are signals for review, not confirmed outbreaks.
