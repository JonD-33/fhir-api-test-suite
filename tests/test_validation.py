"""Data quality: the server must reject or flag records that break the FHIR rules."""

import pytest

from fhir_client.builders import patient

pytestmark = pytest.mark.validation


def _errors(outcome: dict) -> list[str]:
    return [i.get("diagnostics", "") for i in outcome.get("issue", []) if i["severity"] in ("error", "fatal")]


def test_validate_accepts_a_well_formed_patient(fhir, run_tag):
    resp = fhir.validate(patient(run_tag))
    assert resp.status_code == 200
    assert _errors(resp.json()) == []


def test_validate_flags_observation_missing_required_status(fhir):
    bad = {"resourceType": "Observation", "code": {"text": "Heart rate"}}
    resp = fhir.validate(bad)
    errors = _errors(resp.json())
    assert any("Observation.status" in e for e in errors), errors


@pytest.mark.parametrize("field, value", [
    ("gender", "robot"),          # not in the AdministrativeGender value set
    ("birthDate", "1985-13-45"),  # month 13, day 45
    ("active", "yes"),            # boolean expected
])
def test_create_rejects_invalid_patient_fields(fhir, run_tag, field, value):
    bad = patient(run_tag, suffix="bad")
    bad[field] = value
    resp = fhir.create(bad)
    assert resp.status_code in (400, 422), f"{field}={value!r} was accepted (HTTP {resp.status_code})"
    assert resp.json()["resourceType"] == "OperationOutcome"


def test_create_rejects_reference_to_a_patient_that_does_not_exist(fhir, run_tag):
    from fhir_client.builders import heart_rate_observation

    resp = fhir.create(heart_rate_observation(run_tag, patient_id=f"missing-{run_tag}"))
    assert resp.status_code in (400, 404, 422)


@pytest.mark.xfail(reason="Finding FND-001: HAPI's default config does not validate on write, so an "
                          "Observation with no status (required, 1..1) is stored. $validate catches it. "
                          "See docs/TEST_RESULTS.md.",
                   strict=False)
def test_create_rejects_observation_missing_required_status(fhir, cleanup):
    bad = {"resourceType": "Observation", "code": {"text": "Heart rate"}}
    resp = fhir.create(bad)
    if resp.status_code == 201:
        cleanup.append(("Observation", resp.json()["id"]))
    assert resp.status_code in (400, 422)
