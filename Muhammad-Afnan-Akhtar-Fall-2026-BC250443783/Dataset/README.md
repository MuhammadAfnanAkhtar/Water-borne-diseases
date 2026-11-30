# Synthetic Dataset Specifications

This directory documents the synthetic demographic and epidemiological data models utilized by the early-warning surveillance engine.

## Synthetic Data Generation
In accordance with public-health privacy standards and university guidelines, no patient-identifiable or private records are included.

The platform uses deterministic synthetic data generation via the management command:
```powershell
python manage.py seed_demo_data
```

This seeds:
- Reference districts across target surveillance areas
- Primary healthcare facilities and district headquarters hospitals
- Baseline disease records (e.g. Typhoid, Cholera, Malaria)
- Historical multi-week reporting periods and case report distributions
- Pre-configured alert rules for baseline threshold evaluation
