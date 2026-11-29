"""A small FHIR R4 REST client used by the test suite.

It wraps the handful of FHIR interactions the tests need (read, create,
update, delete, search and $validate) and sends the correct FHIR media type.
"""

from __future__ import annotations

import requests

FHIR_JSON = "application/fhir+json"


class FhirClient:
    def __init__(self, base_url: str, timeout: float = 30.0) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"Accept": FHIR_JSON, "Content-Type": FHIR_JSON})

    def _url(self, path: str) -> str:
        return f"{self.base_url}/{path.lstrip('/')}"

    def capability(self) -> requests.Response:
        return self.session.get(self._url("metadata"), timeout=self.timeout)

    def read(self, resource_type: str, resource_id: str) -> requests.Response:
        return self.session.get(self._url(f"{resource_type}/{resource_id}"), timeout=self.timeout)

    def vread(self, resource_type: str, resource_id: str, version: str) -> requests.Response:
        return self.session.get(
            self._url(f"{resource_type}/{resource_id}/_history/{version}"), timeout=self.timeout
        )

    def create(self, resource: dict) -> requests.Response:
        return self.session.post(self._url(resource["resourceType"]), json=resource, timeout=self.timeout)

    def update(self, resource: dict) -> requests.Response:
        path = f"{resource['resourceType']}/{resource['id']}"
        return self.session.put(self._url(path), json=resource, timeout=self.timeout)

    def delete(self, resource_type: str, resource_id: str) -> requests.Response:
        return self.session.delete(self._url(f"{resource_type}/{resource_id}"), timeout=self.timeout)

    def search(self, resource_type: str, params: dict | None = None) -> requests.Response:
        return self.session.get(self._url(resource_type), params=params or {}, timeout=self.timeout)

    def validate(self, resource: dict) -> requests.Response:
        path = f"{resource['resourceType']}/$validate"
        return self.session.post(self._url(path), json=resource, timeout=self.timeout)

    def post_raw(self, path: str, body: str) -> requests.Response:
        return self.session.post(self._url(path), data=body, timeout=self.timeout)
