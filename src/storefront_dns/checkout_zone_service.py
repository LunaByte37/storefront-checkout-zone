"""Tenant lifecycle decisions for a storefront checkout domain."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Mapping


class TenantState(StrEnum):
    PENDING_DNS = "pending_dns"
    ACTIVE = "active"
    CLOSED = "closed"


@dataclass(frozen=True)
class CheckoutOnboarding:
    tenant_id: str
    domain: str
    verification: str


@dataclass(frozen=True)
class TenantZone:
    tenant_id: str
    domain: str
    zone_id: str
    state: TenantState


class CheckoutZoneService:
    def __init__(self, gateway: Any) -> None:
        self.gateway = gateway

    def onboard(self, request: CheckoutOnboarding) -> TenantZone:
        created = self.gateway.add_domain(request.domain, request.tenant_id)
        zone_id = self._zone_id(created)
        self.gateway.upsert_checkout_record(zone_id, request.tenant_id, request.verification)
        self.gateway.verify_domain(request.domain)
        return TenantZone(request.tenant_id, request.domain, zone_id, TenantState.ACTIVE)

    def inspect(self, tenant_id: str, domain: str) -> Mapping[str, object]:
        zone_id = self._zone_id(self.gateway.get_domain(domain))
        return {"tenant_id": tenant_id, "zone_id": zone_id, "records": self.gateway.list_records(zone_id)}

    def offboard(self, tenant_id: str, domain: str) -> TenantZone:
        zone_id = self._zone_id(self.gateway.get_domain(domain))
        self.gateway.delete_domain(domain)
        return TenantZone(tenant_id, domain, zone_id, TenantState.CLOSED)

    @staticmethod
    def _zone_id(payload: Mapping[str, object]) -> str:
        zone_id = payload.get("zone_id")
        if not isinstance(zone_id, str) or not zone_id:
            raise ValueError("Domain response did not include zone_id")
        return zone_id
