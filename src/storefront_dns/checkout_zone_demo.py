"""Runnable checkout-domain onboarding command."""

from __future__ import annotations

import argparse

from .checkout_zone_service import CheckoutOnboarding, CheckoutZoneService
from .infrai_dns_gateway import InfraiDnsGateway


def main() -> None:
    parser = argparse.ArgumentParser(description="Onboard a storefront checkout domain")
    parser.add_argument("--tenant", required=True)
    parser.add_argument("--domain", required=True)
    parser.add_argument("--verification", required=True)
    args = parser.parse_args()

    service = CheckoutZoneService(InfraiDnsGateway())
    zone = service.onboard(CheckoutOnboarding(args.tenant, args.domain, args.verification))
    print(f"tenant {zone.tenant_id} is {zone.state} for {zone.domain}")


if __name__ == "__main__":
    main()
