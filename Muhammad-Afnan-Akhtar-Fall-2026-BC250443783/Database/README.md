# Database Architecture and Specifications

This directory contains specifications and migration documentation for the Disease Surveillance and Early-Warning Platform.

## Database Schema Highlights
- **Locations (`locations` app):** `District`, `Facility` models defining spatial hierarchies.
- **Disease Registry (`diseases` app):** `Disease` model with codes, transmission types, and ICD references.
- **Reporting (`reporting` app):** `ReportingPeriod` and `DiseaseReport` models tracking period-wise case frequencies.
- **Early-Warning Engine (`early_warning` app):** `AlertRule` and `Alert` models capturing thresholds, triggers, and triage status.
- **Notifications (`notifications` app):** `Notification` model for dispatching alerts to designated roles.
- **Audit Logging (`audit` app):** Immutable audit trail entries for critical lifecycle events.

All active schema migrations are stored under their respective applications in `Source-Code/apps/*/migrations/`.
