"""Shared fixtures: the client, a unique tag per run, and automatic clean-up."""

from __future__ import annotations

import os
import uuid

import pytest

from fhir_client import FhirClient
from fhir_client.builders import patient

DEFAULT_BASE_URL = "https://hapi.fhir.org/baseR4"


@pytest.fixture(scope="session")
def base_url() -> str:
    return os.environ.get("FHIR_BASE_URL", DEFAULT_BASE_URL)


@pytest.fixture(scope="session")
def fhir(base_url) -> FhirClient:
    client = FhirClient(base_url)
    resp = client.capability()
    if resp.status_code != 200:
        pytest.exit(f"FHIR server at {base_url} is not reachable (HTTP {resp.status_code})", returncode=3)
    return client


@pytest.fixture(scope="session")
def run_tag() -> str:
    """Short unique tag so this run's records never collide with anyone else's."""
    return uuid.uuid4().hex[:10]


@pytest.fixture
def cleanup(fhir):
    """Collect (resourceType, id) pairs; delete them after the test, children first."""
    created: list[tuple[str, str]] = []
    yield created
    for resource_type, resource_id in reversed(created):
        fhir.delete(resource_type, resource_id)


@pytest.fixture
def created_patient(fhir, run_tag, cleanup) -> dict:
    resp = fhir.create(patient(run_tag, suffix=uuid.uuid4().hex[:6]))
    assert resp.status_code == 201, resp.text
    body = resp.json()
    cleanup.append(("Patient", body["id"]))
    return body
