# Test Results

## Latest run

| Item | Value |
|---|---|
| Date | 2026-11-29 |
| Server | HAPI FHIR 9.0.0, FHIR 4.0.1 (`hapiproject/hapi:v9.0.0-1`, local Docker) |
| Client | Python 3.13, pytest 9.1, requests 2.34 |
| Result | **26 run · 25 passed · 1 xfailed · 0 failed** |
| Duration | about 1 second |
| Data left on server afterwards | 0 Patients, 0 Observations |

| Area | Passed | Expected failures |
|---|---|---|
| Smoke | 3 | 0 |
| Patient lifecycle | 4 | 0 |
| Clinical records | 3 | 0 |
| Search | 5 | 0 |
| Validation | 6 | 1 (FND-001) |
| Negative | 4 | 0 |

## Defects and observations

### FND-001: Observation with no `status` is stored

This is a configuration finding, not a server bug. HAPI FHIR is designed to store
incoming resources without full validation unless validation on write is switched on.
It matters because many teams deploy it with the defaults.

| Field | Detail |
|---|---|
| Type | Finding (configuration risk) |
| Risk | Medium |
| Test | `test_create_rejects_observation_missing_required_status` (TC-22, marked `xfail`) |
| Steps | POST `/Observation` with `{"resourceType": "Observation", "code": {"text": "Heart rate"}}` |
| Expected by the FHIR spec | `Observation.status` is required (cardinality 1..1), so the record is not valid FHIR. |
| Actual | 201 Created. The record is stored without a status. |
| Why | The server checks that the JSON is well formed and that codes and dates parse, but by default it does not enforce cardinality on write. `$validate` on the same body does return an error on `Observation.status` (TC-17 passes). |
| Healthcare impact | A result with no status can't be told apart as preliminary, final or entered in error. A downstream system could treat a draft lab value as final. |
| How to close it | Enable HAPI's request validating interceptor so writes are validated, or have every client call `$validate` before saving. With either in place, TC-22 would pass and the `xfail` marker should come off. |

### Rerun with validation on write switched on

To confirm the fix for FND-001, the suite was rerun against the same image started with
`hapi.fhir.validation.requests_enabled=true`.

| Result | Detail |
|---|---|
| FND-001 | Closed. The Observation with no status is rejected with **422** and TC-22 passes (`XPASS`). |
| New: FND-002 | Malformed JSON (TC-25) now returns **500 Internal Server Error** instead of 400. |

### FND-002: malformed JSON returns 500 when validation is on

| Field | Detail |
|---|---|
| Type | Defect (server error handling) |
| Risk | Low to medium |
| Test | `test_malformed_json_returns_400` (TC-25) |
| Configuration | `hapi.fhir.validation.requests_enabled=true` |
| Steps | POST `/Patient` with the body `{"resourceType": "Patient",` |
| Expected | 400 Bad Request. The client sent broken JSON. |
| Actual | 500, with diagnostics `HAPI-0331 ... JsonSyntaxException`. |
| Impact | A 5xx tells the sending system the server failed, so it may retry the same broken message forever or page an on-call engineer, instead of fixing its own data. |
| Note | With default settings the same request correctly returns 400. Turning on one safeguard changed another behaviour, which is why a full regression run after a config change matters. |

### What worked well

- Referential integrity is enforced: a Patient with Observations can't be deleted (409), and an Observation can't point at a Patient that doesn't exist.
- Version history is kept: after an update, version 1 is still readable through `_history/1`.
- Invalid codes, dates and data types are rejected with a clear `OperationOutcome`.

## Not yet run

- Against the public HAPI server at `https://hapi.fhir.org/baseR4`. Its configuration can differ from the Docker image, especially for validation and delete rules.
