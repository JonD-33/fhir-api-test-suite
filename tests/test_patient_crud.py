"""The full life of a Patient record: create, read, update, version history, delete."""

import pytest

pytestmark = pytest.mark.crud


def test_create_patient_returns_201_with_id_and_location(fhir, run_tag, cleanup):
    from fhir_client.builders import patient

    resp = fhir.create(patient(run_tag, suffix="create"))
    assert resp.status_code == 201
    body = resp.json()
    cleanup.append(("Patient", body["id"]))
    assert body["resourceType"] == "Patient"
    assert body["id"]
    assert body["meta"]["versionId"] == "1"
    assert f"Patient/{body['id']}" in resp.headers["Location"]


def test_read_patient_returns_what_was_stored(fhir, created_patient):
    resp = fhir.read("Patient", created_patient["id"])
    assert resp.status_code == 200
    body = resp.json()
    assert body["name"] == created_patient["name"]
    assert body["gender"] == "female"
    assert body["birthDate"] == "1985-04-12"
    assert body["identifier"][0]["value"] == created_patient["identifier"][0]["value"]


def test_update_patient_bumps_version_and_keeps_history(fhir, created_patient):
    changed = dict(created_patient)
    changed["telecom"] = [{"system": "phone", "value": "555-0199", "use": "mobile"}]
    resp = fhir.update(changed)
    assert resp.status_code == 200
    assert resp.json()["meta"]["versionId"] == "2"

    current = fhir.read("Patient", created_patient["id"]).json()
    assert current["telecom"][0]["value"] == "555-0199"

    original = fhir.vread("Patient", created_patient["id"], "1")
    assert original.status_code == 200
    assert original.json()["telecom"][0]["value"] == "555-0100"


def test_delete_patient_then_read_returns_410_gone(fhir, run_tag):
    from fhir_client.builders import patient

    patient_id = fhir.create(patient(run_tag, suffix="delete")).json()["id"]
    resp = fhir.delete("Patient", patient_id)
    assert resp.status_code in (200, 204)
    assert fhir.read("Patient", patient_id).status_code == 410
