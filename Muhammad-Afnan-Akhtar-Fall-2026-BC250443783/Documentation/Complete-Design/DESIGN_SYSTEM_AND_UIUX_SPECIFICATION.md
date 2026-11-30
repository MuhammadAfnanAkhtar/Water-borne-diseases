# Disease Surveillance and Early-Warning Platform (DSEWP)
## Master UI/UX Design System & Product Specification

> [!NOTE]
> **Product Title:** Disease Surveillance and Early-Warning Platform (DSEWP)  
> **Product Subtitle:** Intelligent Disease Monitoring, Predictive Analytics and Public Health Early Warnings  
> **Target Scope:** High-fidelity enterprise healthcare SaaS interface for institutional disease monitoring, early warnings, outbreak investigation, and predictive analytics (Initial primary diseases: **Malaria** and **Typhoid** in Pakistan public health context).  
> **Design Standards:** WCAG 2.1 AA Compliant, 8pt Spacing Grid, Enterprise Data Density, Dark/Light Mode Dual-Theming.

---

```mermaid
flowchart TD
    subgraph Public_Domain["A. Public Health Intelligence Portal"]
        Home["A1. Portal Homepage"] --> About["A2. About DSEWP"]
        Home --> Platform["A3. Platform Overview"]
        Home --> Diseases["A4. Malaria & Typhoid Intelligence"]
        Home --> Resources["A5. Guidelines & Resources"]
        Home --> Contact["A6. Institutional Inquiries"]
    end

    subgraph Auth_Gateway["B. Authentication & Access Gateway"]
        Login["B1. Dual-Factor Auth Login"]
        Forgot["B2. Password Recovery"]
        Verify["B3. Institutional Account Setup"]
        Pending["B4. Clearance Verification"]
    end

    subgraph App_Shell["C. Secure Application Core"]
        AdminDash["D1. National Administrator Command Center"]
        SurvDash["D2. Epidemiological Surveillance Officer Dashboard"]
        InvestDash["D3. Field Outbreak Investigator Dashboard"]
        ExecDash["D4. Executive Public Health Leadership Dashboard"]
    end

    Public_Domain --> Login
    Login --> App_Shell

    App_Shell --> SurvMod["E. Case Surveillance"]
    App_Shell --> IngestMod["F. Data Ingestion & Quality"]
    App_Shell --> AnalyticsMod["G. Trend Analytics"]
    App_Shell --> ForecastMod["H. Predictive Forecasting"]
    App_Shell --> HotspotsMod["I. Geographic Hotspots"]
    App_Shell --> EarlyWarningMod["J. Early Warnings & Alerts"]
    App_Shell --> InvestMod["K. Outbreak Investigations"]
    App_Shell --> ReportsMod["L. Intelligence Reports"]
    App_Shell --> AdminMod["M/N. Admin & Governance"]
```

---

## 1. Brand Identity & Visual Language

### 1.1 Brand Symbol & Meaning
The DSEWP identity synthesizes four symbolic vectors:
1. **The Epidemiological Signal:** An expanding radar-wave pulse symbolizing continuous surveillance.
2. **The Clinical Guardian Shield:** A protective geometry conveying institutional reliability and national biosecurity.
3. **The Data Matrix:** Interconnected analytical nodes reflecting real-time facility-level reporting and machine learning forecasts.
4. **The Public Health Cross:** A subtle medical cross integrated into the core convergence point.

*Logotype Anatomy:*
- **Wordmark:** `DSEWP` (rendered in *Plus Jakarta Sans* 800-weight, uppercase with high kerning).
- **Sub-label:** `Disease Surveillance & Early-Warning Platform` (*Inter* 500-weight, uppercase tracking `+0.08em`).
- **Institutional Tagline:** *Intelligent Disease Monitoring, Predictive Analytics & Public Health Early Warnings*.

### 1.2 Comprehensive Colour System

The color palette is calibrated for high data density, long analytical shifts, and critical decision-making under operational pressure.

```mermaid
flowchart LR
    subgraph Brand_Core["Primary Core"]
        P1["Deep Navy<br>#10243A"]
        P2["Midnight Blue<br>#142B45"]
        P3["Healthcare Teal<br>#0D9488"]
        P4["Bright Teal<br>#14B8A6"]
        P5["Cyan Accent<br>#22D3EE"]
    end
    subgraph Status_Scale["Epidemiological Severity Scale"]
        S1["Critical Alert<br>#DC2626"]
        S2["High Risk<br>#EA580C"]
        S3["Moderate Risk<br>#D97706"]
        S4["Low Baseline<br>#16A34A"]
        S5["Informational<br>#2563EB"]
    end
    subgraph Neutral_Scale["Surface & Chrome"]
        N1["App Canvas<br>#F5F8FC"]
        N2["Surface Card<br>#FFFFFF"]
        N3["Border Subtle<br>#E2E8F0"]
        N4["Slate Secondary<br>#475569"]
        N5["Cool Muted<br>#94A3B8"]
    end
```

#### Detailed Token Mapping (Light vs. Dark Mode)

| Token Name | Light Mode Value | Dark Mode Value | Usage / Semantic Role |
|---|---|---|---|
| `--bg-canvas` | `#F5F8FC` | `#0B1522` | Deep application viewport canvas |
| `--surface-card` | `#FFFFFF` | `#112032` | Elevated analytical cards and tables |
| `--surface-elevated` | `#FFFFFF` | `#172A41` | Modals, flyouts, dropdown menus |
| `--surface-muted` | `#EAF4FA` | `#1A2F49` | Table headers, secondary toolbars, badges |
| `--border-subtle` | `#E2E8F0` | `#1E3550` | Dividers, card strokes, grid lines |
| `--border-strong` | `#CBD5E1` | `#2A486C` | Active input outlines, focused states |
| `--text-primary` | `#10243A` | `#F8FAFC` | Primary headlines, metric values, table data |
| `--text-secondary` | `#475569` | `#94A3B8` | Body text, descriptions, table headers |
| `--text-muted` | `#94A3B8` | `#64748B` | Footers, disabled states, chart axes |
| `--brand-teal` | `#0D9488` | `#14B8A6` | Primary CTAs, active nav items, key trends |
| `--brand-cyan` | `#22D3EE` | `#38BDF8` | Analytics secondary highlight, sparklines |
| `--risk-critical` | `#DC2626` | `#EF4444` | Severity Level 4, threshold breach >200% |
| `--risk-high` | `#EA580C` | `#F97316` | Severity Level 3, threshold breach 100–199% |
| `--risk-moderate` | `#D97706` | `#FBBF24` | Severity Level 2, threshold breach 50–99% |
| `--risk-low` | `#16A34A` | `#22C55E` | Baseline normal operations (<50% increase) |

> [!IMPORTANT]
> **Accessibility Rule:** Color is *never* used as the sole conveyor of risk status. Every risk indicator, alert card, and map polygon pairs hex codes with standardized textual tags (`CRITICAL`, `HIGH`, `MODERATE`, `LOW`) and distinct Lucide glyphs.

### 1.3 Strategic Gradient Specifications

Gradients are strictly reserved for high-impact visual anchors:
1. **Hero & Authentication Gradient:** `linear-gradient(135deg, #10243A 0%, #142B45 60%, #0D9488 100%)`
2. **Predictive Analytics Highlight:** `linear-gradient(90deg, rgba(13,148,136,0.15) 0%, rgba(34,211,238,0.15) 100%)`
3. **Critical Alert Pulse Banner:** `linear-gradient(90deg, rgba(220,38,38,0.08) 0%, rgba(234,88,12,0.04) 100%)`
4. **KPI Elevation Card:** `linear-gradient(180deg, #FFFFFF 0%, #F8FBFE 100%)` (Light) / `linear-gradient(180deg, #132438 0%, #102033 100%)` (Dark).

### 1.4 Typography Hierarchy (Modular 1.250 Scale)

*Base Typeface:* **Plus Jakarta Sans** (Headings & Metric Figures) and **Inter** (Data grids, system forms, and micro-labels).

```
Display Large:   36px / 44px Line Height / 800 Weight / Tracking -0.025em (Hero Headlines)
Title 1:         28px / 36px Line Height / 700 Weight / Tracking -0.020em (Section Headers)
Title 2:         22px / 28px Line Height / 600 Weight / Tracking -0.015em (Card Headers)
Title 3:         18px / 24px Line Height / 600 Weight / Tracking -0.010em (Sub-headers)
Metric Large:    32px / 36px Line Height / 800 Weight / Monospaced Tabular Figures (KPIs)
Body Regular:    14px / 20px Line Height / 400 Weight (General Content)
Body Medium:     14px / 20px Line Height / 500 Weight (Key Descriptions, Buttons)
Caption / Label: 12px / 16px Line Height / 600 Weight / Tracking +0.020em (Table Headers, Badges)
Micro Mono:      11px / 14px Line Height / 500 Weight / Tabular Numbers (Timestamps, Lat/Long)
```

---

## 2. Product Information Architecture & Role Matrix

The platform serves four primary public health stakeholder profiles, each provided with an tailored operating view.

```mermaid
classDiagram
    class UserRole {
        <<enumeration>>
        SUPER_ADMINISTRATOR
        SURVEILLANCE_OFFICER
        FIELD_INVESTIGATOR
        EXECUTIVE_LEADERSHIP
    }

    class ModuleAccess {
        +SurveillanceReporting
        +DataIngestionValidation
        +EpidemiologicalAnalytics
        +PredictiveForecasting
        +GeographicHotspots
        +EarlyWarningAlerts
        +OutbreakInvestigations
        +InstitutionalReports
        +GovernanceAudit
    }

    UserRole --> ModuleAccess : Governs
```

### 2.1 Role-Based Access Control (RBAC) Permissions Matrix

| Platform Module | Super Administrator | Surveillance Officer | Field Investigator | Executive / Read-Only |
|---|---|---|---|---|
| **Public Portal & Resources** | Full Access | Full Access | Full Access | Full Access |
| **National Overview Dashboard** | Full Control | District Scoped | Assignment Scoped | Full Read-Only |
| **Case Surveillance List & Entry** | View / Add / Edit / Delete | View / Add / Edit (Assigned) | View Related Cases | Read-Only |
| **Data Upload & Validation Engine** | View / Upload / Ingest | Upload / Ingest (Assigned) | No Access | Read-Only Reports |
| **Epidemiological Analytics & Trends** | Full Multi-District | District / Tehsil Scoped | Assigned District | Full Cross-District Read |
| **AI Predictive Forecasting (ARIMA/LSTM)** | Full Model Configuration | View District Forecasts | View Local Forecasts | Read Executive Summary |
| **Geographic Hotspot Surveillance** | All Provinces & Districts | District Hotspots | Investigation Zones | National Risk View |
| **Alert Rules Configuration** | Define / Enable / Edit Rules | View Active Rules | View Active Rules | View Rule Definitions |
| **Alert Management (Triage/Escalate)** | Full Override & Close | Acknowledge & Triage | Action & Update | Read-Only |
| **Outbreak Investigation Tracking** | Assign & Review All | Initiate & Collaborate | Execute Assigned & Close | Read Summary Reports |
| **Reporting & Export Engine** | Build & Schedule All | Export District Reports | Export Case Dossiers | Export Executive Summaries |
| **User & Access Management** | Provision / Revoke Roles | No Access | No Access | No Access |
| **Immutable Audit Logging** | Full System Inspection | District Action Log | Personal Activity Log | Governance Oversight View |

---

## 3. High-Fidelity Module Design Specifications

### Part A — Public-Facing Website (Portal)
- **A1. Portal Homepage:**
  - *Navbar:* Logo mark with pulsing live surveillance indicator (`SYSTEM STATUS: OPERATIONAL · 15 REGIONS MONITORED`), navigation links with subtle underline transitions, language toggle (`EN / UR`), and "Institutional Access" CTA.
  - *Hero Section:* High-contrast navy-to-midnight gradient with animated vector particle grid representing interconnected healthcare facilities. Prominent headline: *"Smarter Disease Surveillance. Earlier Public Health Action."* Dual CTAs: *Access Platform* (Directs to secure login) and *Explore Surveillance Capabilities* (Smooth scrolls to architectural features).
  - *Live Surveillance Ticker:* Real-time synthetic counter showing `300 Facility Reports Validated`, `15 Monitored Districts`, `2 Monitored Pathogens (Malaria & Typhoid)`, `98.4% On-Time Reporting Rate`.
  - *Pathogen Intelligence Cards:* Dedicated focus on Malaria (*Plasmodium falciparum/vivax*) and Typhoid (*Salmonella Typhi*), detailing transmission vectors, incubation surveillance, laboratory criteria, and early warning thresholds.
  - *Interactive Architecture Walkthrough:* Step-by-step visual workflow demonstrating the lifecycle from Facility Ingestion $\rightarrow$ Automated Validation $\rightarrow$ Early-Warning Rule Evaluation $\rightarrow$ Outbreak Investigation $\rightarrow$ Containment.
  - *Footer:* Official institutional disclaimer: *"Demonstration Data — Decision Support Only. Not for Clinical Diagnosis. National Disease Surveillance and Early-Warning Platform (DSEWP)."*

- **A2. About & Mission:** Public health rationale, data minimization standards, and operational framework.
- **A3. Platform Overview:** Detailed interactive diagram showcasing backend micro-services, PostgreSQL relational consistency, and early warning engines.
- **A4. Disease Information Dossiers:** Comprehensive surveillance indicators, standard case definitions (Suspected, Probable, Confirmed), and specimen tracking parameters.
- **A5. Resources & Guides:** Downloadable epidemiological manuals, reporting calendar templates (EPI-weeks), and surveillance glossary.
- **A6. Contact & Technical Support:** Secure institutional contact form with department routing, incident reporting guidelines, and administrative contact protocols.

---

### Part B — Authentication & Institutional Access Gateway
- **B1. Split-Screen Authentication Portal:**
  - *Left Showcase Panel:* Deep navy gradient with vector radar backdrop, active status metrics, security badges (ISO 27001 / HIPAA Data Minimization compliant architecture), and verified user testimonials from District Health Officers.
  - *Right Authentication Panel:* Clean white surface with DSEWP emblem, role selection quick-hint, email input with automated domain verification, password input with show/hide toggle and strength meter, "Remember Institutional Workstation" checkbox, and secure login submission.
  - *Security Enforcement:* Explicit warning banner: *"Authorized Public Health Personnel Only. All logins, queries, and IP addresses are cryptographically logged in accordance with National Public Health Security Regulations."*
- **B2 to B8. Account State Views:** Forgot password workflow with timed magic token verification, password reset form with complexity validator, institutional access approval pending screen, session expiration notice with re-authentication modal, and 403 Forbidden access denied view.

---

### Part C — Application Shell & Universal Navigation Architecture
- **Desktop Grid (1440px / 1280px):**
  - *Fixed 260px Collapsible Sidebar:* Logo unit, status indicator, grouped navigational hierarchies with collapsible disclosure sections (`SURVEILLANCE`, `INTELLIGENCE`, `RESPONSE`, `REPORTING`, `ADMINISTRATION`), active pill highlights with 3px left border teal indicator, and user badge with role chip.
  - *Top Utility Navigation Bar (64px height):* Global breadcrumb trails, universal quick-search (`Cmd/Ctrl + K`) querying cases, alerts, districts, and reports, district filter quick-switcher, role-simulation switcher (for live demonstration), notification bell with unread badge pulse, theme switcher (Light/Dark mode), and user profile dropdown.
  - *Slide-Over Notification Center:* Grouped by `Critical Alerts`, `Investigation Updates`, and `Data Upload Summaries`, with quick-action links to dismiss, mark read, or jump to record.

---

### Part D — Role-Based Dashboards

#### D1. National Administrator Command Center
- **KPI Metrics Ribbon:**
  1. *Total Surveillance Cases:* `4,892` (↑12.4% vs previous 30-day baseline)
  2. *Active Early Warnings:* `14 Alerts` (2 Critical, 5 High, 7 Moderate)
  3. *High-Risk Outbreak Hotspots:* `3 Districts` (Lahore, Faisalabad, Karachi East)
  4. *Reporting Facility Compliance:* `96.8%` (142 of 148 sentinel facilities submitted)
- **Primary Visualizations:**
  - *Bi-Disease Epidemiological Curve (Line Chart with Date Scrubbing):* Malaria weekly confirmed cases versus Typhoid incidence with 3-year rolling median baseline.
  - *District Vulnerability Matrix (Horizontal Bar Chart):* Case load broken down by District (Lahore, Karachi, Rawalpindi, Faisalabad, Multan).
  - *Alert Severity Donut & Triage Pipeline:* Real-time status breakdown (Open, Acknowledged, Investigating, Resolved).
  - *Recent Activity Audit Table:* Live feed of system ingestion events, rule triggerings, and investigator dispatches.

#### D2. Surveillance Officer Dashboard
- Focus on daily case submission logs, data quality warnings, unverified facility reports, and local district anomaly alerts.
- Quick action buttons: *Log Urgent Disease Case*, *Upload Facility Batch CSV*, *Trigger Manual District Review*.

#### D3. Field Outbreak Investigator Dashboard
- Focus on assigned alerts, investigation deadlines, rapid diagnostic test (RDT) verification tallies, and field containment milestone checklists.
- Quick action buttons: *Submit Field Assessment*, *Request Diagnostic Reagents*, *Escalate to District Health Officer*.

#### D4. Executive Public Health Leadership Dashboard
- High-level decision intelligence: disease burden comparisons, healthcare capacity indices, 30-day forecast projection envelopes, and one-click *Download National Bi-Weekly Epidemiological Brief (PDF)*.

---

### Part E — Disease Surveillance Module (Cases)
- **E1. Disease Case Ledger (Table):**
  - Filter Ribbon: Multi-select Pathogen (Malaria / Typhoid), District, Reporting Facility, Case Status (Suspected, Confirmed, Discarded), Date Range Picker.
  - Table Columns: Case ID (UUID snippet), Pathogen Badge, Patient Demographic (Age Group, Gender), District & Tehsil, Reporting Facility, Diagnosis Method (Microscopy / Blood Culture / Rapid Diagnostic Test), Reporting Date, Verification Badge, Context Actions Menu.
  - Pagination, Column Visibility toggle, CSV Export, and Empty/Loading skeleton states.
- **E2. Structured Case Registration Form:**
  - Multi-step wizard with validation:
    1. *Reporting Context:* Facility selection, Report Date, Submitting Officer.
    2. *Clinical & Pathogen Parameters:* Disease (Malaria: *P. falciparum / P. vivax*; Typhoid: *S. Typhi*), Onset Date, Hospitalization Status, Clinical Symptoms checklist.
    3. *Geographic & Demographic Data:* District, Tehsil, Union Council, Age Group, Travel History in prior 14 days.
    4. *Diagnostic Evidence:* Test type, Result titer, Lab Reference ID, Notes.

---

### Part F — Data Ingestion & Validation Engine
- **F1. Batch Upload Center:**
  - Drag-and-drop file upload target supporting `.csv`, `.xlsx`, `.json` with schema format guides and downloadable standardized template files.
- **F2 & F3. Automated Schema & Epidemiological Validation Pipeline:**
  - Real-time pre-flight parser evaluating:
    1. *Structure Integrity:* Required headers, non-empty cells, date format adherence (`YYYY-MM-DD`).
    2. *Geographic Referential Integrity:* Verification that facility code belongs to stated district and valid administrative boundary.
    3. *Epidemiological Validity Checks:* Duplicate report detection, zero/negative count flags, closed reporting period restrictions, statistical outlier warnings.
  - Visual summary card: *Total Parsed Rows*, *Valid Rows*, *Warning Rows*, *Fatal Errors* with drilldown modal explaining exact row/column defects.
- **F4 & F5. Ingestion History & Audit Log:**
  - History table tracking batch uploads, processing durations, error logs, and atomic rollback actions.

---

### Part G — Epidemiological Analytics & Trend Exploration
- **G1 to G5. Analytical Workbenches:**
  - *Comparative Pathogen Trajectory:* Dual-axis line and area charts contrasting Malaria seasonal monsoonal spikes against Typhoid summer water-borne patterns.
  - *Attack Rate & Incidence per 100,000 Population:* Standardized epidemiological metrics per district based on census estimates.
  - *Demographic Pyramids & Gender Distribution Charts:* Grouped bars showing age-specific vulnerability patterns.
  - *Data Completeness & Reporting Timeliness Heatmap:* Grid visualizing reporting compliance across 15 sentinel facilities over consecutive epidemiological weeks.

---

### Part H — AI Forecasting & Predictive Modeling
- **H1 to H4. Predictive Analytics Dashboard:**
  - *Forecast Display Chart:* Historical observed case points (solid navy line), 4-week ARIMA/LSTM predicted values (dashed bright teal line), and 95% Confidence Interval envelope (translucent cyan band).
  - *Model Performance Scorecards:* Mean Absolute Error (MAE: `4.12`), Root Mean Squared Error (RMSE: `6.85`), Mean Absolute Percentage Error (MAPE: `8.2%`).
  - *Scenario Simulation Slider:* Interactive input allowing health officers to simulate impact of intervention coverage (e.g. vector control campaigns, clean water supply interventions) on predicted 8-week case trajectory.

---

### Part I — Geographic Hotspot & Spatial Risk Monitoring
- **I1 to I4. Interactive Map Interface:**
  - Dynamic GIS view rendered with custom high-contrast cartographic styling for Pakistan provinces and districts.
  - *Choropleth Layer:* District incidence rate shading (Green = Baseline $\rightarrow$ Yellow = Warning $\rightarrow$ Red = Hotspot).
  - *Cluster Nodes:* Pulsing radial markers on high-incidence clusters (Lahore, Faisalabad, Rawalpindi, Multan, Karachi).
  - *Map Drawer / Inspector:* Clicking any district opens a detailed flyout panel displaying 30-day case count, active alert status, bed occupancy rate, and primary reporting facilities.

---

### Part J — Early-Warning & Alert Management (Core Engine)
- **J1. Alert Command Center:**
  - Prominent triage board displaying alerts grouped by status: `NEW / UNACKNOWLEDGED` (pulsing red alert badge), `UNDER REVIEW`, `INVESTIGATION DISPATCHED`, `RESOLVED`.
- **J2 & J3. Alert Dossier & Decision Support Screen:**
  - *Alert Header:* Alert Code (e.g. `ALT-2026-MAL-004`), Pathogen, District, Severity Badge (`CRITICAL`), Generation Timestamp.
  - *Triggering Evidence Breakdown:*
    - *Observed Cases:* `130 Cases` in current week.
    - *Calculated Baseline:* `35 Cases` (historical 2-period moving average).
    - *Percentage Increase:* `+271.4%` (Threshold condition: $\ge 100\%$ breach).
    - *Active Rule Name:* *Malaria Rapid Cluster Spike Rule v2.1*.
  - *Action Execution Bar:* One-click operational buttons:
    - `Acknowledge Alert` (Assigns timestamp and user ID).
    - `Dispatch Outbreak Investigation` (Opens investigation modal pre-populated with alert context).
    - `Escalate to Provincial Health Authority` (Sends high-priority dispatch).
    - `Resolve with Explanation` (Prompts required closure rationale form).
- **J4 & J5. Configurable Threshold & Alert Rule Manager:**
  - Administrative interface to configure Absolute Threshold Rules, Percentage Increase Rules, and Consecutive Week Moving Average baselines per disease.
- **J6. Immutable Audit Timeline:**
  - Vertical timeline logging every triage action, assignment change, and escalation with cryptographic actor signature.

---

### Part K — Field Outbreak Investigation Management
- **K1 to K6. Complete Investigation Workflow:**
  - *Kanban & Table Views:* Grouped by `Assigned`, `Field Deployment`, `Laboratory Testing`, `Intervention Deployed`, `Closed`.
  - *Investigation Dossier:* Linked alert context, field team roster, GPS coordinates of suspected contamination point, water source testing results (for Typhoid), vector breeding site index (for Malaria), and attached epidemiological survey documents.
  - *Field Case Action Log:* Chronological record of rapid interventions (e.g. indoor residual spraying, chlorine tablet distribution, localized antibiotic prophylaxis).

---

### Part L — Reporting & Intelligence Exports
- **L1 to L4. Automated Report Generator:**
  - Multi-format report builder: Weekly Epidemiological Bulletin (WHO standard format), District Risk Summary, Pathogen Surveillance Briefing.
  - *Interactive Report Preview:* High-fidelity document viewer complete with institutional letterhead, executive summaries, vector charts, tabular appendices, and digital certification signatures.
  - Export capabilities: Vector PDF, Clean CSV dataset, and formatted Excel sheets.

---

### Part M & N — Administration, Governance & Audit Logging
- **M1 to M4. User Directory & Role Assignment:**
  - Searchable user management interface, active session monitoring, two-factor authentication enforcement, and district jurisdiction assignments.
- **N1 to N3. Cryptographic Audit Trail:**
  - Tamper-evident system activity ledger recording User, Action (`AUTH_LOGIN`, `CASE_CREATED`, `ALERT_RESOLVED`, `RULE_MODIFIED`), Target Model, Timestamp, and IP Address.
- **N4 & N5. System Health & Micro-Service Monitor:**
  - Real-time diagnostic panel displaying PostgreSQL connection pool latency, Celery task queue health, Redis cache hit ratio, and forecasting model inference throughput.

---

### Part O — User Profile, Notification Preferences & Accessibility
- User profile editing, password rotation with session termination, granular notification preference matrices (Email / In-App / SMS Alerts for Critical/High severity only), accessibility contrast toggles, and localized language preferences.

---

## 4. Reusable Component Library & Design Tokens

```
==================================================================================
DSEWP COMPONENT ATOMS & MOLECULES SPECIFICATION
==================================================================================
1. Buttons:
   - Primary:        bg-[#0D9488] text-white hover:bg-[#0F766E] shadow-sm rounded-lg
   - Secondary:      bg-white border border-[#E2E8F0] text-[#10243A] hover:bg-[#F8FAFC]
   - Destructive:    bg-[#DC2626] text-white hover:bg-[#B91C1C]
   - Ghost / Icon:   p-2 text-[#475569] hover:bg-[#EAF4FA] rounded-md transition
2. Badges & Chips:
   - Critical:       bg-red-50 text-red-700 border border-red-200 font-semibold
   - High:           bg-orange-50 text-orange-700 border border-orange-200
   - Moderate:       bg-amber-50 text-amber-700 border border-amber-200
   - Low:            bg-emerald-50 text-emerald-700 border border-emerald-200
   - Pathogen (Mal): bg-teal-50 text-teal-800 border border-teal-200 font-bold
   - Pathogen (Typ): bg-cyan-50 text-cyan-800 border border-cyan-200 font-bold
3. Data Tables:
   - Header:         bg-[#F8FAFC] text-[12px] font-semibold text-[#475569] uppercase
   - Row:            border-b border-[#E2E8F0] hover:bg-[#F1F5F9] transition
   - Cells:          py-3 px-4 text-[13px] text-[#10243A] align-middle
4. Metric Cards:
   - Container:      bg-white border border-[#E2E8F0] rounded-xl p-5 shadow-sm
   - Header:         text-[13px] font-medium text-[#475569] flex justify-between
   - Value:          text-[28px] font-extrabold text-[#10243A] tracking-tight
   - Delta Tag:      inline-flex items-center text-[12px] font-semibold px-2 py-0.5
==================================================================================
```

---

## 5. End-to-End Interactive User Journeys

The design integrates six interconnected user pathways:

```mermaid
sequenceDiagram
    autonumber
    actor Officer as Surveillance Officer
    participant Upload as Data Ingestion Engine
    participant Engine as Early-Warning Engine
    actor Admin as Public Health Administrator
    actor Inv as Field Investigator

    Officer->>Upload: Uploads Weekly Facility Batch (CSV)
    Upload->>Upload: Validates Schema, Boundaries & Pathogen Codes
    Upload->>Engine: Ingests 300 Validated Records
    Engine->>Engine: Evaluates Moving Average & Threshold Rules
    Note over Engine: Rule "Malaria Rapid Spike" Breached in Lahore (+185%)
    Engine->>Admin: Triggers Critical Alert Notification
    Admin->>Admin: Reviews Supporting Epidemiological Evidence
    Admin->>Inv: Dispatches Outbreak Investigation Dossier
    Inv->>Inv: Conducts Rapid Field Diagnostics & Vector Survey
    Inv->>Admin: Submits Containment Report with Action Items
    Admin->>Engine: Resolves Alert with Documented Audit Rationale
```

---

## 6. Verification & Standards Compliance

- **WCAG 2.1 AA Checklist:** Color contrast $\ge 4.5:1$ on all body text; $\ge 3:1$ on large metric numbers and graphical icons. Full keyboard navigability (`Tab`, `Shift+Tab`, `Enter`, `Escape`) across all modals, dropdowns, and drawers.
- **Privacy Standard:** Zero personally identifiable health information (PHI) displayed. All synthetic demonstration patient records utilize anonymized age-cohort groupings (`0–4`, `5–14`, `15–49`, `50+`) and standardized facility codes.
- **Institutional Context:** Geographically grounded in Pakistan's provincial and district health structures (Punjab, Sindh, Khyber Pakhtunkhwa, Balochistan, Islamabad Capital Territory).
