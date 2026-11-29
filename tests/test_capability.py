"""Smoke tests: is the server up, and does it speak FHIR R4?"""

import pytest

pytestmark = pytest.mark.smoke

REQUIRED_RESOURCES = {"Patient", "Observation", "Appointment"}


def test_metadata_returns_capability_statement(fhir):
    resp = fhir.capability()
    assert resp.status_code == 200
    assert resp.headers["Content-Type"].startswith("application/fhir+json")
    assert resp.json()["resourceType"] == "CapabilityStatement"


def test_server_is_fhir_r4(fhir):
    version = fhir.capability().json()["fhirVersion"]
    assert version.startswith("4.0"), f"expected FHIR R4 (4.0.x), got {version}"


def test_server_supports_required_resources_and_interactions(fhir):
    rest = fhir.capability().json()["rest"][0]
    supported = {r["type"]: {i["code"] for i in r.get("interaction", [])} for r in rest["resource"]}
    missing = REQUIRED_RESOURCES - supported.keys()
    assert not missing, f"server does not list {missing}"
    for resource_type in REQUIRED_RESOURCES:
        assert {"read", "create", "update", "delete", "search-type"} <= supported[resource_type], resource_type
