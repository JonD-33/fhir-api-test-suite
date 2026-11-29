"""Builders for synthetic FHIR R4 resources.

Every resource made here is fake. Each one carries an identifier under
TEST_SYSTEM with a per-run tag, so the suite can find and clean up only
its own data, even on a shared public server.
"""

from __future__ import annotations

TEST_SYSTEM = "urn:jond33:fhir-api-test-suite"


def identifier(run_tag: str, suffix: str) -> dict:
    return {"system": TEST_SYSTEM, "value": f"{run_tag}-{suffix}"}


def patient(run_tag: str, suffix: str = "patient", family: str = "Testpatient",
            given: str = "Alex", gender: str = "female", birth_date: str = "1985-04-12") -> dict:
    return {
        "resourceType": "Patient",
        "identifier": [identifier(run_tag, suffix)],
        "active": True,
        "name": [{"use": "official", "family": f"{family}{run_tag}", "given": [given]}],
        "gender": gender,
        "birthDate": birth_date,
        "telecom": [{"system": "phone", "value": "555-0100", "use": "home"}],
    }


def heart_rate_observation(run_tag: str, patient_id: str, bpm: int = 72) -> dict:
    """A vital-signs Observation coded with LOINC 8867-4 (heart rate)."""
    return {
        "resourceType": "Observation",
        "identifier": [identifier(run_tag, f"hr-{bpm}")],
        "status": "final",
        "category": [{
            "coding": [{
                "system": "http://terminology.hl7.org/CodeSystem/observation-category",
                "code": "vital-signs",
                "display": "Vital Signs",
            }]
        }],
        "code": {"coding": [{"system": "http://loinc.org", "code": "8867-4", "display": "Heart rate"}]},
        "subject": {"reference": f"Patient/{patient_id}"},
        "effectiveDateTime": "2026-01-15T09:30:00Z",
        "valueQuantity": {
            "value": bpm,
            "unit": "beats/minute",
            "system": "http://unitsofmeasure.org",
            "code": "/min",
        },
    }


def appointment(run_tag: str, patient_id: str) -> dict:
    return {
        "resourceType": "Appointment",
        "identifier": [identifier(run_tag, "appt")],
        "status": "booked",
        "description": "Annual wellness visit (synthetic test data)",
        "start": "2026-03-02T16:00:00Z",
        "end": "2026-03-02T16:30:00Z",
        "participant": [{
            "actor": {"reference": f"Patient/{patient_id}"},
            "status": "accepted",
        }],
    }
