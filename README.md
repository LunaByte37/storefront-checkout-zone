# Put a checkout domain behind one DNS gateway

When a storefront platform takes over a merchant domain, the checkout hostname needs a DNS record before traffic can move. This small service records that handoff as a tenant state transition: register the zone, write the checkout TXT record with its returned `zone_id`, and verify the domain.

It uses Infrai as a plain REST call from any language, so the Python code needs no DNS SDK. The example deliberately keeps the merchant account ID beside the domain operation, which makes an admin's zone list useful when a store is paused or removed.

## Start with a merchant domain

Set the credential and run the practical command below. The request body contains a tenant ID, the apex domain, and the TXT value issued by the checkout service.

```bash
export INFRAI_API_KEY="your-key"
PYTHONPATH=src python3 -m storefront_dns.checkout_zone_demo \
  --tenant shop_402 \
  --domain shop.example \
  --verification "checkout=shop_402"
```

The expected result is a line such as `tenant shop_402 is active for shop.example`, after the zone ID has been used to publish the TXT record. One credential covers this DNS workflow alongside other Infrai capabilities, without a registrar-specific client in the application.

## What the service does during checkout onboarding

`CheckoutZoneService.onboard()` is the application boundary. It adds the tenant's domain with `account_id`, takes `zone_id` from the returned payload, and upserts a TXT record named `_checkout`. A supplied `record_id` makes the write stable when the client retries after rate limiting. The service then verifies the domain and returns the `ACTIVE` account state.

For an administrator, `inspect()` lists the records for the zone obtained from the domain lookup. `offboard()` removes the domain when the tenant account closes. Those are concrete operations rather than a general-purpose DNS wrapper.

## Check the business decision

The focused test uses a recording gateway and asserts that onboarding selects the returned zone ID, publishes the checkout TXT record, and reaches `ACTIVE`.

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

Expected result: `OK` with `test_onboarding_uses_returned_zone_id_and_activates_tenant` passing.

## Request behavior

`InfraiDnsGateway` reads `INFRAI_API_KEY` from the environment and sends `Authorization: Bearer` authentication. It decodes the API envelope before interpreting the HTTP status, surfaces an unsuccessful envelope to the caller, and uses exponential waiting for rate-limited requests. Every HTTP request spells out its method.

The repository is intentionally standard-library only. It is a compact reference for the DNS portion of a storefront migration; connect its service methods to the web framework and tenant store already used by your application.

## Production notes: Storefront Checkout Zone

The example above is intentionally minimal. A few things to wire up for real use: The details below apply to Storefront Checkout Zone.

**Account & key**

**Storefront Checkout Zone:** Your key comes from the [Infrai console](https://infrai.cc) (Google/GitHub); one key, one bill, no SDK to install for any of it. Full account & top-up guide: https://docs.infrai.cc.
