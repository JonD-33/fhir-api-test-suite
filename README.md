# FHIR API Test Suite

![tests](https://github.com/JonD-33/fhir-api-test-suite/actions/workflows/tests.yml/badge.svg)

Automated API tests for a **FHIR R4** server, written in Python with `pytest` and `requests`.
The suite creates, reads, updates, searches and deletes synthetic patient records,
and checks that the server rejects data that breaks the FHIR rules.

**26 tests · 25 pass · 1 expected failure documenting a configuration finding** ([results](docs/TEST_RESULTS.md))

## Why this matters in healthcare

FHIR (Fast Healthcare Interoperability Resources) is the HL7 standard that hospitals,
EHR vendors, insurers and health apps use to exchange records over a REST API. In the US,
the 21st Century Cures Act requires certified EHRs to offer FHIR APIs, so patient apps,
portals and payer systems all depend on them.

When a FHIR API is wrong, the cost is clinical: a lab result filed under the wrong patient,
a deleted patient whose results are left orphaned, or a record with a missing status that
a downstream system misreads. These tests check those risks directly:

| Risk in a real clinic | What the suite checks |
|---|---|
| A record is saved but comes back different | Create then read returns identical name, gender, birth date, identifier |
| Edits overwrite history | Updates bump the version and the old version is still readable |
| Results end up attached to a patient who doesn't exist | Observation pointing at a missing Patient is rejected |
| A patient is deleted while their results remain | Deleting a Patient that still has Observations returns 409 Conflict |
| Bad data enters the record | Invalid gender codes, impossible dates and wrong types are rejected |
| Searching finds the wrong person | Identifier search returns exactly one match |

## What's tested

| Area | File | Tests |
|---|---|---|
| Smoke: server is up and speaks FHIR R4 | `tests/test_capability.py` | 3 |
| Patient lifecycle (create, read, update, history, delete) | `tests/test_patient_crud.py` | 4 |
| Clinical records: heart-rate Observation (LOINC 8867-4), Appointment, referential integrity | `tests/test_clinical_resources.py` | 3 |
| Search: identifier, name + birth date, empty results, paging, Observations by patient | `tests/test_search.py` | 5 |
| Validation: `$validate`, invalid fields, broken references | `tests/test_validation.py` | 7 |
| Negative: unknown ids, unknown types, broken JSON, type mismatch | `tests/test_negative.py` | 4 |

Full detail is in the [test plan](docs/TEST_PLAN.md).

## Project layout

```
fhir-api-test-suite/
├── fhir_client/
│   ├── client.py        # thin FHIR REST client (read, create, update, delete, search, $validate)
│   └── builders.py      # builds synthetic Patient, Observation and Appointment resources
├── tests/               # the test suite, grouped by area
│   └── conftest.py      # shared fixtures: server client, per-run tag, automatic clean-up
├── docs/
│   ├── TEST_PLAN.md
│   └── TEST_RESULTS.md
├── docker-compose.yml   # optional local FHIR server
├── .github/workflows/tests.yml   # runs the suite on every push
├── pytest.ini
└── requirements.txt
```

## Setup and run (Windows PowerShell)

You need Python 3.10 or newer. These commands call the virtual environment's Python
directly, so they work even when PowerShell blocks scripts like `Activate.ps1`.

```powershell
git clone https://github.com/JonD-33/fhir-api-test-suite.git
cd fhir-api-test-suite
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest -v
```

By default the tests run against the public HAPI FHIR test server at
`https://hapi.fhir.org/baseR4`. It's free and shared, so it can be slow or briefly down.

### Use a different server

Set `FHIR_BASE_URL` before running:

```powershell
$env:FHIR_BASE_URL = "http://localhost:8080/fhir"
.venv\Scripts\python.exe -m pytest -v
```

### Run your own server (optional, needs Docker Desktop)

```powershell
docker compose up -d
# wait about a minute, then:
$env:FHIR_BASE_URL = "http://localhost:8080/fhir"
.venv\Scripts\python.exe -m pytest -v
docker compose down
```

### Run one group of tests

```powershell
.venv\Scripts\python.exe -m pytest -m smoke
.venv\Scripts\python.exe -m pytest -m validation
```

Markers: `smoke`, `crud`, `search`, `validation`, `negative`.

### Save a report

```powershell
.venv\Scripts\python.exe -m pytest --junitxml=reports/junit.xml
```

## How the tests stay safe on a shared server

- **Synthetic data only.** Every patient is made up (for example `Alex Testpatient`, phone `555-0100`). No real patient data is used anywhere.
- **Tagged per run.** Each record carries an identifier under `urn:jond33:fhir-api-test-suite` plus a random run tag, so searches only ever match this run's records.
- **Cleaned up.** A fixture deletes everything a test created, children before parents, even when the test fails.

## Continuous integration

`.github/workflows/tests.yml` starts a HAPI FHIR 9.0.0 server as a service container and
runs the full suite on every push and pull request. The JUnit report is saved as a build artifact.

## Results

Latest run: **25 passed, 1 xfailed** against HAPI FHIR 9.0.0 (FHIR 4.0.1).
The expected failure, FND-001, is a configuration finding rather than a server bug: with its
default settings the server stores an Observation with no `status`, even though FHIR requires
one, because it doesn't validate on write. Turning on HAPI's request validating interceptor
closes it. See [TEST_RESULTS.md](docs/TEST_RESULTS.md).

## Tech

Python · pytest · requests · FHIR R4 · HAPI FHIR · Docker · GitHub Actions

## License

MIT
