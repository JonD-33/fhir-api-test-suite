"""Error handling: wrong ids, wrong types and broken JSON get clear errors, not crashes."""

import pytest

pytestmark = pytest.mark.negative


def test_read_unknown_patient_returns_404_operation_outcome(fhir, run_tag):
    resp = fhir.read("Patient", f"does-not-exist-{run_tag}")
    assert resp.status_code == 404
    assert resp.json()["resourceType"] == "OperationOutcome"


def test_unknown_resource_type_returns_4xx(fhir):
    assert fhir.search("Spaceship").status_code in (400, 404)


def test_malformed_json_returns_400(fhir):
    resp = fhir.post_raw("Patient", '{"resourceType": "Patient",')
    assert resp.status_code == 400


def test_body_type_must_match_url(fhir):
    resp = fhir.post_raw("Patient", '{"resourceType": "Observation", "status": "final", "code": {"text": "x"}}')
    assert resp.status_code == 400
