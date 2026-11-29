# Test Plan: FHIR R4 API

## 1. Objective

Verify that a FHIR R4 server stores, returns, searches and validates core clinical
resources correctly, and that it protects data integrity when given bad input.

## 2. Scope

**In scope**

- `CapabilityStatement` (`/metadata`)
- `Patient`: create, read, update, version read (`_history`), delete, search
- `Observation`: create (vital sign, LOINC 8867-4 heart rate), search by subject and code
- `Appointment`: create, update status to cancelled
- `$validate` operation
- Error handling for invalid ids, types and payloads

**Out of scope**

- Authentication and SMART on FHIR authorization (public test servers are open)
- Performance and load
- Bulk data (`$export`), subscriptions, terminology services
- Profiles beyond base FHIR R4 (for example US Core)

## 3. Approach

- Black-box API testing over HTTP with `pytest` and `requests`.
- Each test arranges its own data with fixtures, acts once, and asserts on status codes and response bodies.
- Test design techniques used:
  - **Equivalence partitioning and boundary values:** invalid dates (`1985-13-45`), out-of-value-set codes (`gender: robot`), wrong data types (`active: "yes"`).
  - **State transition:** Appointment `booked` → `cancelled`; Patient created → updated (v1 → v2) → deleted (`410 Gone`).
  - **Error guessing:** broken JSON, body type that doesn't match the URL, references to records that don't exist.
- All data is synthetic and tagged with a per-run identifier; a fixture deletes it afterwards.

## 4. Environment

| Item | Value |
|---|---|
| Default server | Public HAPI FHIR R4 test server, `https://hapi.fhir.org/baseR4` |
| CI server | `hapiproject/hapi:v9.0.0-1` Docker image (HAPI FHIR 9.0.0, FHIR 4.0.1) |
| Client | Python 3.10+, pytest 8, requests 2 |
| Configuration | `FHIR_BASE_URL` environment variable |

## 5. Test cases

| ID | Test | Expected result | Type |
|---|---|---|---|
| TC-01 | GET `/metadata` | 200, `CapabilityStatement`, FHIR JSON content type | Smoke |
| TC-02 | FHIR version | `fhirVersion` starts with `4.0` | Smoke |
| TC-03 | Supported resources | Patient, Observation, Appointment list read, create, update, delete, search | Smoke |
| TC-04 | Create Patient | 201, server id, `versionId` 1, `Location` header | CRUD |
| TC-05 | Read Patient | Stored name, gender, birth date, identifier match what was sent | CRUD |
| TC-06 | Update Patient | 200, `versionId` 2; version 1 still readable with old phone | CRUD |
| TC-07 | Delete Patient | 200/204; later read returns 410 Gone | CRUD |
| TC-08 | Create heart-rate Observation | 201; subject, LOINC code, value and UCUM unit stored | CRUD |
| TC-09 | Book then cancel Appointment | 201 then 200; status reads `cancelled` | CRUD / state |
| TC-10 | Delete Patient that has Observations | 409 Conflict; Patient still readable | Integrity |
| TC-11 | Search by identifier | Bundle `searchset` with exactly that Patient | Search |
| TC-12 | Search by family + birthdate | Patient is in results | Search |
| TC-13 | Search with no match | 200, empty Bundle | Search |
| TC-14 | `_count=2` with 3 matches | 2 entries and a `next` link | Search |
| TC-15 | Observations by subject + code | Exactly the two readings for that patient | Search |
| TC-16 | `$validate` good Patient | No errors in OperationOutcome | Validation |
| TC-17 | `$validate` Observation with no status | Error on `Observation.status` | Validation |
| TC-18–20 | Create Patient with invalid gender, date, boolean | 400/422 with OperationOutcome | Validation |
| TC-21 | Observation referencing missing Patient | 400/404/422 | Validation |
| TC-22 | Create Observation with no status | 400/422 per the FHIR spec (**xfail: finding FND-001**, server default does not validate on write) | Validation |
| TC-23 | Read unknown id | 404 with OperationOutcome | Negative |
| TC-24 | Unknown resource type | 400/404 | Negative |
| TC-25 | Malformed JSON | 400 | Negative |
| TC-26 | Body type doesn't match URL | 400 | Negative |

## 6. Entry and exit criteria

- **Entry:** `/metadata` answers 200. If it doesn't, the run stops with exit code 3 rather than reporting 26 misleading failures.
- **Exit:** all tests pass, or fail only as known, documented findings (marked `xfail` with a finding id and how to close it).

## 7. Risks

| Risk | Mitigation |
|---|---|
| Public server is shared, slow or reset | Per-run tags, clean-up, and a pinned Docker server in CI |
| Server configuration differs (validation, referential integrity) | Results record the server and version; `FHIR_BASE_URL` makes reruns easy |
| Test data left behind | Clean-up fixture deletes children before parents, even on failure |
