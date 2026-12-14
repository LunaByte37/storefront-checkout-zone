"""Small HTTP boundary for the DNS operations used by checkout onboarding."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
import time
from typing import Any, Mapping
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


class InfraiError(RuntimeError):
    """An unsuccessful API envelope that callers can map to their response."""

    def __init__(self, code: str, detail: Mapping[str, Any], status_code: int) -> None:
        super().__init__(code)
        self.code = code
        self.detail = detail
        self.status_code = status_code


class TransportError(RuntimeError):
    """A response without a usable API envelope."""


@dataclass(frozen=True)
class ApiEnvelope:
    ok: bool
    data: Mapping[str, Any]
    error: Mapping[str, Any]
    metadata: Mapping[str, Any]


class InfraiDnsGateway:
    base_url = "https://api.infrai.cc"

    def __init__(self, api_key: str | None = None, attempts: int = 3) -> None:
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.attempts = attempts

    def add_domain(self, domain: str, account_id: str) -> Mapping[str, Any]:
        return self._send("POST", "/v1/dns/domain/add", {"domain": domain, "account_id": account_id})

    def get_domain(self, domain: str) -> Mapping[str, Any]:
        return self._send("GET", "/v1/dns/domain/get", {"domain": domain})

    def verify_domain(self, domain: str) -> Mapping[str, Any]:
        return self._send("POST", "/v1/dns/domain/verify", {"domain": domain})

    def delete_domain(self, domain: str) -> Mapping[str, Any]:
        return self._send("DELETE", "/v1/dns/domain/delete", {"domain": domain})

    def list_records(self, zone_id: str) -> Mapping[str, Any]:
        return self._send("GET", "/v1/dns/record/list", {"zone_id": zone_id})

    def upsert_checkout_record(self, zone_id: str, tenant_id: str, content: str) -> Mapping[str, Any]:
        body = {
            "zone_id": zone_id,
            "record_type": "TXT",
            "name": "_checkout",
            "content": content,
            "record_id": f"checkout-{tenant_id}",
            "metadata": {"tenant": tenant_id},
        }
        return self._send("PUT", "/v1/dns/record/upsert", body)

    def _send(self, method: str, path: str, fields: Mapping[str, Any]) -> Mapping[str, Any]:
        for attempt in range(self.attempts):
            request = self._request(method, path, fields)
            try:
                with urlopen(request, timeout=15) as response:
                    status_code = response.status
                    retry_after = response.headers.get("Retry-After")
                    raw_body = response.read()
            except HTTPError as response:
                status_code = response.code
                retry_after = response.headers.get("Retry-After")
                raw_body = response.read()
            except URLError as error:
                raise TransportError(str(error.reason)) from error

            envelope = self._decode(raw_body, status_code)
            if status_code == 429 and attempt + 1 < self.attempts:
                time.sleep(self._retry_delay(attempt, retry_after))
                continue
            if not envelope.ok:
                code = str(envelope.error.get("code", "error"))
                raise InfraiError(code, envelope.error, status_code)
            if status_code >= 500:
                raise TransportError(f"HTTP {status_code}")
            return envelope.data
        raise TransportError("Rate limit retries exhausted")

    def _request(self, method: str, path: str, fields: Mapping[str, Any]) -> Request:
        if method in {"GET", "DELETE"}:
            query = urlencode(fields)
            return Request(
                f"{self.base_url}{path}?{query}",
                headers={"Authorization": f"Bearer {self.api_key}"},
                method=method,
            )
        payload = json.dumps(fields).encode("utf-8")
        return Request(
            f"{self.base_url}{path}",
            data=payload,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method=method,
        )

    @staticmethod
    def _decode(raw_body: bytes, status_code: int) -> ApiEnvelope:
        try:
            value = json.loads(raw_body)
        except json.JSONDecodeError as error:
            raise TransportError(f"HTTP {status_code} returned no JSON envelope") from error
        if not isinstance(value, dict):
            raise TransportError(f"HTTP {status_code} returned an invalid envelope")
        return ApiEnvelope(
            ok=bool(value.get("ok")),
            data=value.get("data") or {},
            error=value.get("error") or {},
            metadata=value.get("metadata") or {},
        )

    @staticmethod
    def _retry_delay(attempt: int, retry_after: str | None) -> float:
        if retry_after and retry_after.isdigit():
            return float(retry_after)
        return float(2**attempt)
