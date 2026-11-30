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
- **Frontend:** Responsive HTML5/Bootstrap 5 interface integrated with Chart.js visualization.
- **Testing:** Unit and integration tests with deterministic synthetic data seeding.

---

## 3. Implementation Status

- [x] Comprehensive SRS and System Architecture Design
- [x] UI/UX Specification and Prototype Templates
- [x] Core Django Application Modules (`accounts`, `locations`, `diseases`, `reporting`, `early_warning`, `analytics`, `notifications`, `audit`)
- [x] Automated Migration Scripts
- [x] Early Warning Alert Generation Service
- [x] Deterministic Synthetic Data Seeding Utility
- [x] Complete Automated Unit Test Suite (11/11 passing)
