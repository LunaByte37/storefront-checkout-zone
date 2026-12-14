import unittest
from typing import Mapping

from storefront_dns.checkout_zone_service import CheckoutOnboarding, CheckoutZoneService, TenantState


class RecordingGateway:
    def __init__(self) -> None:
        self.calls: list[tuple[str, object]] = []

    def add_domain(self, domain: str, account_id: str) -> Mapping[str, object]:
        self.calls.append(("add_domain", (domain, account_id)))
        return {"zone_id": "zone_checkout_402"}

    def get_domain(self, domain: str) -> Mapping[str, object]:
        return {"zone_id": "zone_checkout_402"}

    def verify_domain(self, domain: str) -> Mapping[str, object]:
        self.calls.append(("verify_domain", domain))
        return {}

    def delete_domain(self, domain: str) -> Mapping[str, object]:
        return {}

    def list_records(self, zone_id: str) -> Mapping[str, object]:
        return {"records": []}

    def upsert_checkout_record(self, zone_id: str, tenant_id: str, content: str) -> Mapping[str, object]:
        self.calls.append(("upsert_checkout_record", (zone_id, tenant_id, content)))
        return {}


class CheckoutZoneServiceTest(unittest.TestCase):
    def test_onboarding_uses_returned_zone_id_and_activates_tenant(self) -> None:
        gateway = RecordingGateway()
        result = CheckoutZoneService(gateway).onboard(
            CheckoutOnboarding("shop_402", "shop.example", "checkout=shop_402")
        )

        self.assertEqual(result.state, TenantState.ACTIVE)
        self.assertEqual(result.zone_id, "zone_checkout_402")
        self.assertEqual(
            gateway.calls,
            [
                ("add_domain", ("shop.example", "shop_402")),
                ("upsert_checkout_record", ("zone_checkout_402", "shop_402", "checkout=shop_402")),
                ("verify_domain", "shop.example"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
