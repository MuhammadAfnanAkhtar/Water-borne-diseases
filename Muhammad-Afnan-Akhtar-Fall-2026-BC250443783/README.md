# Disease Surveillance and Early-Warning Platform – Early Warnings

**Course:** CS619 Final Year Project  
**Semester:** Fall 2026  
**Student Name:** Muhammad Afnan Akhtar  
**Student ID:** BC250443783  
**Group ID:** F26PROJECTFF756  
**Supervisor:** Dr. Mushtaq Hussain  
**Department:** Computer Science, Virtual University of Pakistan  

---

## 1. Project Overview

The **Disease Surveillance and Early-Warning Platform (DSEWP)** is a role-based public-health web application designed to collect, aggregate, and analyze water-borne disease surveillance data. It provides health authorities with proactive early warnings by comparing ongoing disease incidence reports against historical baseline thresholds, identifying unusual surges, and generating actionable, traceable alerts.

### Key Objectives
- **Structured Case Reporting:** Capture standardized disease reports from registered health facilities across districts.
- **Automated Aggregation:** Aggregate surveillance metrics by disease, district, facility, and reporting period without exposing sensitive patient-identifiable data.
- **Early-Warning Engine:** Continuously evaluate threshold rules (e.g., standard deviation deviations, historical averages) to trigger early warning alerts with audit-trailed severity levels.
- **Decision-Support Workflow:** Enable public health officials to review, investigate, acknowledge, escalate, or resolve alerts.
- **Interactive Dashboards & Analytics:** Provide visual trend analysis, district comparisons, and reporting dashboards.

---

## 2. Technology Stack

- **Backend Framework:** Python 3.12+, Django 5.x
- **API & Security:** Django REST Framework, Django CSRF/Session Security, Role-Based Access Control (RBAC)
- **Database:** SQLite (Development / Testing) / PostgreSQL (Production)
- **Frontend / UI:** Bootstrap 5, Vanilla JavaScript, Chart.js, HTML5/CSS3
- **Configuration & Environment:** `django-environ` with `.env` separation
- **Testing:** Django Unit Testing Framework, synthetic deterministic test fixtures

---

## 3. Directory Structure

```text
Muhammad-Afnan-Akhtar-Fall-2026-BC250443783/
├── README.md                           # Main student project documentation
├── Project_Details.md                  # Project details matching repository contribution guidelines
├── Documentation/                      # Comprehensive technical and design documentation
│   ├── SRS/                            # Software Requirements Specification & Blueprint
│   ├── Complete-Design/                # UI/UX Specification & Design System
│   ├── Diagrams/                       # System architecture and workflow diagrams
│   └── PHASE_4_2_*.md                  # Implementation and acceptance reports
├── Source-Code/                        # Django web application source code
│   ├── apps/                           # Modular Django applications
│   │   ├── accounts/                   # User authentication and RBAC
│   │   ├── analytics/                  # Statistical calculations and aggregation
│   │   ├── audit/                      # Audit trail logging
│   │   ├── core/                       # Core navigation, views, and landing dashboard
│   │   ├── diseases/                   # Disease registry and metadata
│   │   ├── early_warning/              # Early-warning detection engine and alerts
│   │   ├── locations/                  # District and facility geographic models
│   │   ├── notifications/              # Alert notification dispatching
│   │   ├── reporting/                  # Case report submission and reporting periods
│   │   └── surveillance/               # Surveillance data monitoring
│   ├── config/                         # Django project settings (base, development, production)
│   ├── scripts/                        # Database verification and initialization utilities
│   ├── static/                         # Static CSS, JavaScript, and asset files
│   ├── templates/                      # Modular Django HTML templates
│   ├── manage.py                       # Django administrative CLI
│   ├── requirements.txt                # Python package dependencies
│   ├── .env.example                    # Template environment variables
│   └── .gitignore                      # Git exclusion rules
├── Database/                           # Database architecture and migration notes
├── Dataset/                            # Synthetic demo data definitions and manifest
└── Screenshots/                        # UI and verification screenshots
```

---

## 4. Installation and Setup Instructions

### Prerequisites
- Python 3.12 or newer installed
- Git installed
- Standard C/C++ build tools (optional, for specific binary wheels)

### Step 1: Navigate to the Source Code
```powershell
cd Muhammad-Afnan-Akhtar-Fall-2026-BC250443783/Source-Code
```

### Step 2: Set Up Virtual Environment
```powershell
python -m venv .venv
# On Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# On Linux/macOS:
source .venv/bin/activate
```

### Step 3: Install Dependencies
```powershell
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables
Copy `.env.example` to create a local `.env` file:
```powershell
copy .env.example .env
```
*(Ensure `.env` contains secure development keys for local use. `.env` is ignored by Git.)*

---

## 5. Database Migrations and Demo Data

### Step 1: Run Database Migrations
```powershell
python manage.py migrate
```

### Step 2: Seed Synthetic Demo Data (Optional)
To populate the database with synthetic disease surveillance data, health facilities, districts, and demo alert rules:
```powershell
python manage.py seed_demo_data
```

### Step 3: Run the Early-Warning Alert Engine
To evaluate reports and generate early warnings:
```powershell
python manage.py generate_alerts
```

---

## 6. Running Tests and System Checks

Execute the automated test suite and Django system integrity checks:
```powershell
# Verify configuration and models:
python manage.py check

# Check for pending model migrations:
python manage.py makemigrations --check --dry-run

# Run full automated test suite:
python manage.py test
```

---

## 7. Starting the Development Server

```powershell
python manage.py runserver
```
Visit `http://127.0.0.1:8000/` in your web browser.
