"""FHIR search: finding records by identifier, name, and linked patient."""

import pytest

from fhir_client.builders import TEST_SYSTEM, heart_rate_observation, patient

pytestmark = pytest.mark.search


def test_search_patient_by_identifier_finds_exactly_one(fhir, created_patient):
    value = created_patient["identifier"][0]["value"]
    resp = fhir.search("Patient", {"identifier": f"{TEST_SYSTEM}|{value}"})
    assert resp.status_code == 200
    bundle = resp.json()
    assert bundle["resourceType"] == "Bundle"
    assert bundle["type"] == "searchset"
    ids = [e["resource"]["id"] for e in bundle.get("entry", [])]
    assert ids == [created_patient["id"]]


def test_search_by_family_name_and_birthdate(fhir, created_patient):
    family = created_patient["name"][0]["family"]
    resp = fhir.search("Patient", {"family": family, "birthdate": "1985-04-12"})
    ids = [e["resource"]["id"] for e in resp.json().get("entry", [])]
    assert created_patient["id"] in ids


def test_search_with_no_match_returns_empty_bundle(fhir, run_tag):
    resp = fhir.search("Patient", {"identifier": f"{TEST_SYSTEM}|no-such-{run_tag}"})
    assert resp.status_code == 200
    bundle = resp.json()
    assert bundle.get("total", 0) == 0
    assert not bundle.get("entry")


def test_count_parameter_pages_results(fhir, run_tag, cleanup):
    for i in range(3):
        body = fhir.create(patient(run_tag, suffix=f"page{i}", family="Pagetest")).json()
        cleanup.append(("Patient", body["id"]))
    resp = fhir.search("Patient", {"family": f"Pagetest{run_tag}", "_count": 2})
    bundle = resp.json()
    assert len(bundle["entry"]) == 2
    assert any(link["relation"] == "next" for link in bundle["link"]), "expected a next-page link"


def test_search_observations_for_one_patient(fhir, run_tag, created_patient, cleanup):
    for bpm in (64, 88):
        obs = fhir.create(heart_rate_observation(run_tag, created_patient["id"], bpm)).json()
        cleanup.append(("Observation", obs["id"]))
    resp = fhir.search("Observation", {"subject": f"Patient/{created_patient['id']}", "code": "http://loinc.org|8867-4"})
    values = sorted(e["resource"]["valueQuantity"]["value"] for e in resp.json()["entry"])
    assert values == [64, 88]
