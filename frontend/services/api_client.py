import os
from typing import Any

import httpx

try:
    import streamlit as st
except ImportError:
    st = None


class APIError(RuntimeError):
    pass


class APIClient:
    def __init__(self, base_url: str | None = None, token: str | None = None) -> None:
        configured_url = base_url
        if configured_url is None:
            configured_url = os.getenv("MEDIRAG_API_URL")
        if configured_url is None and st is not None:
            try:
                configured_url = st.secrets.get("MEDIRAG_API_URL")
            except Exception:
                configured_url = None
        self.base_url = (configured_url or "http://127.0.0.1:8000").rstrip("/")
        self.token = token

    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    def request(self, method: str, path: str, **kwargs: Any) -> Any:
        headers = dict(kwargs.pop("headers", {}))
        headers.update(self._headers())
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.request(method, f"{self.base_url}{path}", headers=headers, **kwargs)
        except httpx.HTTPError as exc:
            raise APIError(
                "Cannot reach the MediRAG API. It may be starting or sleeping "
                f"on the free hosting service. Check the backend URL and try again. ({exc})"
            ) from exc
        if response.status_code >= 400:
            try:
                detail = response.json().get("detail", response.text)
            except ValueError:
                detail = response.text
            raise APIError(str(detail))
        if response.status_code == 204:
            return None
        return response.json()

    def login(self, email: str, password: str) -> dict[str, Any]:
        return self.request("POST", "/api/auth/login", json={"email": email, "password": password})

    def me(self) -> dict[str, Any]:
        return self.request("GET", "/api/auth/me")

    def patients(self) -> list[dict[str, Any]]:
        return self.request("GET", "/api/patients")

    def patient(self, patient_id: str) -> dict[str, Any]:
        return self.request("GET", f"/api/patients/{patient_id}")

    def records(self, patient_id: str) -> list[dict[str, Any]]:
        return self.request("GET", f"/api/patients/{patient_id}/records")

    def documents(self, patient_id: str) -> list[dict[str, Any]]:
        return self.request("GET", f"/api/patients/{patient_id}/documents")

    def document_status(self, document_id: str) -> dict[str, Any]:
        return self.request("GET", f"/api/documents/{document_id}/status")

    def upload_document(self, patient_id: str, filename: str, content: bytes) -> dict[str, Any]:
        return self.request(
            "POST",
            f"/api/patients/{patient_id}/documents",
            files={"file": (filename, content)},
        )

    def rag_query(self, query: str, patient_reference: str, category: str | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {"query": query, "patient_reference": patient_reference}
        if category:
            payload["category"] = category
        return self.request("POST", "/api/rag/query", json=payload)

    def generate_summary(
        self,
        patient_reference: str,
        summary_type: str,
        category: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "patient_reference": patient_reference,
            "summary_type": summary_type,
        }
        if category:
            payload["category"] = category
        return self.request("POST", "/api/summaries/generate", json=payload)

    def summary_history(self) -> list[dict[str, Any]]:
        return self.request("GET", "/api/summaries/history")

    def audit_logs(self) -> list[dict[str, Any]]:
        return self.request("GET", "/api/audit-logs")

    def download_document(self, document_id: str) -> bytes:
        headers = self._headers()
        try:
            with httpx.Client(timeout=30.0) as client:
                response = client.get(
                    f"{self.base_url}/api/documents/{document_id}/download",
                    headers=headers,
                )
        except httpx.HTTPError as exc:
            raise APIError(f"Cannot download the document: {exc}") from exc
        if response.status_code >= 400:
            raise APIError("The original document is unavailable or not authorized")
        return response.content
