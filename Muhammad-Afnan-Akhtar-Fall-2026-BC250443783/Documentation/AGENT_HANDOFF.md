# Agent Handoff — Start Here

1. Read `../CS619_Disease_Surveillance_Project_Blueprint.md` if it is available in the workspace; otherwise use the supplied blueprint as the authoritative planning reference.
2. Inspect this repository before modifying it.
3. Preserve `apps.accounts.User` as the configured custom user model. Do not change `AUTH_USER_MODEL` after the first migration.
4. Install requirements, configure PostgreSQL, run `python manage.py check`, generate migrations, and run tests.
5. Do not implement later domain modules until Phase 1 checks pass.
6. Do not invent requirements absent from the official project specification. Ask for the VULMS specification if a requirement is unclear.
7. Use synthetic aggregate data only. Never seed real personal health information.
8. Report exact commands, outcomes, files changed, and unresolved issues.
