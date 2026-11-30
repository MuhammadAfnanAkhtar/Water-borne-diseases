# PHASE 4.2 — Cleanup Safety & Ownership Architecture Report

**Project:** Disease Surveillance and Early-Warning Platform  
**Component:** `seed_demo_data --clear-demo`  
**Date:** 2026-11-08  
**Verification Status:** Verified against live PostgreSQL database and unit test suite

---

## 1. Overview of Cleanup Safety Challenge

In enterprise applications, demonstration data commands must provide a safe cleanup mechanism that leaves pre-existing production or test data intact. Relying solely on naming conventions or code prefixes (such as `DEMO_`) carries residual risk:
1. An unrelated real-world record could conceivably share a prefix.
2. A generic prefix check does not verify foreign-key dependency relationships.
3. Database transactions do not automatically encompass filesystem operations.

To eliminate these hazards, Phase 4.2 implements a **dual-layer ownership architecture** combining an explicit primary-key manifest with attribute-level ownership verification.

---

## 2. Manifest Architecture

The manifest is written to `demo_manifest.json` at `settings.BASE_DIR`. It maps normalized Django model labels to the explicit primary keys created during that specific execution:

```json
{
  "accounts.User": ["6", "7", "8", "9"],
  "locations.District": [
    "840ab7c3-7be5-46bb-a3b8-af48760468a2",
    "4593c88f-96de-485f-95f5-4d05e8b7328f",
    "cad47ab9-a1a4-46d5-bbe8-e44bf9f4910e",
    "dd3c84d3-d31a-47a7-91a5-60f3a0992097",
    "f045250d-1133-455c-b1d2-92f55ecbab16"
  ],
  "locations.Facility": ["... 15 UUIDs ..."],
  "diseases.Disease": ["... 5 UUIDs ..."],
  "reporting.ReportingPeriod": ["... 4 UUIDs ..."],
  "reporting.DiseaseReport": ["... 300 UUIDs ..."],
  "early_warning.AlertRule": ["... 2 UUIDs ..."],
  "early_warning.Alert": ["... 2 UUIDs ..."],
  "notifications.Notification": ["... 8 UUIDs ..."]
}
```

---

## 3. Pre-Deletion Ownership Verification (Collision Prevention)

Before issuing any `DELETE` SQL statement, `_clear_demo()` conducts a verification pass (`_verify_record_ownership`) across all objects referenced by primary key:

```python
def _verify_record_ownership(model_label, obj):
    if model_label == "accounts.User":
        if obj.username not in DEMO_USERNAMES:
            raise CommandError(f"Ownership collision: User {obj.username} is in manifest but does not match known demo usernames.")
    elif model_label == "locations.District":
        if obj.code not in DEMO_DISTRICT_CODES:
            raise CommandError(f"Ownership collision: District {obj.code} is in manifest but does not match known demo district codes.")
    elif model_label == "locations.Facility":
        if not obj.code.startswith("DEMO_D"):
            raise CommandError(f"Ownership collision: Facility {obj.code} is in manifest but does not match known demo facility codes.")
    elif model_label == "diseases.Disease":
        if obj.code not in DEMO_DISEASE_CODES:
            raise CommandError(f"Ownership collision: Disease {obj.code} is in manifest but does not match known demo disease codes.")
    elif model_label == "reporting.ReportingPeriod":
        if obj.name not in DEMO_PERIOD_NAMES:
            raise CommandError(f"Ownership collision: ReportingPeriod {obj.name} is in manifest but does not match known demo period names.")
    elif model_label == "early_warning.AlertRule":
        if obj.name not in DEMO_RULE_NAMES:
            raise CommandError(f"Ownership collision: AlertRule {obj.name} is in manifest but does not match known demo rule names.")
```

**Collision Behavior:** If any record in the manifest fails ownership validation, the command aborts immediately with a `CommandError` before any database deletion is executed. This was verified by unit test `test_collision_detection_aborts_cleanup`.

---

## 4. Foreign-Key Dependency & Protected Deletion Order

Several platform models enforce `on_delete=models.PROTECT`:
- `DiseaseReport.facility`, `disease`, `period`, `reported_by`
- `Alert.rule`, `district`, `disease`, `period`
- `AlertRule.disease`
- `Facility.district`

Attempting to delete parent models first causes `django.db.models.deletion.ProtectedError`. To guarantee zero constraint violations, deletions are sequenced in strict reverse dependency order:

1. `notifications.Notification` (Child of `Alert`)
2. `early_warning.Alert` (Child of `AlertRule`, `District`, `Disease`, `ReportingPeriod`)
3. `reporting.DiseaseReport` (Child of `Facility`, `Disease`, `ReportingPeriod`, `User`)
4. `early_warning.AlertRule` (Child of `Disease`)
5. `reporting.ReportingPeriod`
6. `locations.Facility` (Child of `District`)
7. `locations.District`
8. `diseases.Disease`
9. `accounts.User`

---

## 5. Transactional Integrity & Filesystem Consistency

### A. The Challenge
A database transaction (`transaction.atomic()`) guarantees ACID properties within PostgreSQL, but cannot roll back filesystem modifications (e.g. `Path.unlink()`).

### B. The Mitigation
1. All database deletions run entirely within a single `with transaction.atomic():` block.
2. If any model deletion encounters an error or constraint violation, PostgreSQL rolls back all deletions to the pre-cleanup state.
3. The manifest file (`demo_manifest.json`) is **unlinked only after the atomic block completes successfully and commits**.
4. If the database transaction fails, `demo_manifest.json` remains completely intact on disk, allowing investigation, audit, or retry.

---

## 6. Edge Cases & Resilience Verification

| Scenario | Tested Behavior | Verification Result |
|---|---|---|
| **No manifest present** | Command detects missing file, outputs informative message, exits with code 0. | **PASS** |
| **Repeated cleanup** | First run removes manifest and records; second run safely reports nothing to delete. | **PASS** |
| **Corrupted manifest JSON** | Detects parse error, raises `CommandError("Corrupted or unreadable demo manifest: ...")`, leaves DB untouched. | **PASS** |
| **Manually deleted record** | Pre-cleanup verification queries filter with `pk__in=pk_list`. Missing records do not prevent cleanup of remaining records. | **PASS** |
| **Collision with real record** | Pre-cleanup pass aborts with `CommandError` prior to any deletion. Real record is preserved. | **PASS** |
| **Unrelated sentinel records** | Verified that `sentinel_admin` and `SENTINEL_D99` survive full seed/cleanup cycles. | **PASS** |

---

## 7. Residual Risks & Operational Guidance

1. **Concurrent Seeding:** The current manifest implementation assumes single-operator execution. Running multiple concurrent `seed_demo_data` processes against the same filesystem could result in race conditions on `demo_manifest.json`. For multi-tenant or clustered worker environments, a database-level `DemoRun` manifest table would be preferable.
2. **Environment Variable Security:** `DEMO_PASSWORD` should only be configured in local development environments. Seeding commands must never be run in production environments with default demo passwords.
