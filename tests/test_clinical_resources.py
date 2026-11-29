"""Clinical records linked to a patient: a lab-style Observation and an Appointment."""

import pytest

from fhir_client.builders import appointment, heart_rate_observation

pytestmark = pytest.mark.crud


def test_create_heart_rate_observation_linked_to_patient(fhir, run_tag, created_patient, cleanup):
    resp = fhir.create(heart_rate_observation(run_tag, created_patient["id"], bpm=72))
    assert resp.status_code == 201
    obs = resp.json()
    cleanup.append(("Observation", obs["id"]))
    assert obs["status"] == "final"
    assert obs["subject"]["reference"] == f"Patient/{created_patient['id']}"
    assert obs["code"]["coding"][0] == {"system": "http://loinc.org", "code": "8867-4", "display": "Heart rate"}
    assert obs["valueQuantity"]["value"] == 72
    assert obs["valueQuantity"]["code"] == "/min"


def test_create_and_cancel_appointment(fhir, run_tag, created_patient, cleanup):
    resp = fhir.create(appointment(run_tag, created_patient["id"]))
    assert resp.status_code == 201
    appt = resp.json()
    cleanup.append(("Appointment", appt["id"]))
    assert appt["status"] == "booked"

    appt["status"] = "cancelled"
    appt["cancelationReason"] = {"text": "Patient request (synthetic)"}
    resp = fhir.update(appt)
    assert resp.status_code == 200
    assert fhir.read("Appointment", appt["id"]).json()["status"] == "cancelled"


def test_cannot_delete_patient_that_still_has_observations(fhir, run_tag, created_patient, cleanup):
    """Referential integrity: a patient with clinical data should not silently vanish."""
    obs = fhir.create(heart_rate_observation(run_tag, created_patient["id"])).json()
    cleanup.append(("Observation", obs["id"]))
    resp = fhir.delete("Patient", created_patient["id"])
    assert resp.status_code == 409, f"expected 409 Conflict, got {resp.status_code}"
    assert fhir.read("Patient", created_patient["id"]).status_code == 200
