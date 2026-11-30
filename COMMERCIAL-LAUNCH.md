# Commercial launch: next gates

The public showcase is in docs/ (GitHub Pages). Its product selection is only a browser-side simulation; no checkout, payment collection, email, analytics, or production license issuance.

checkout_sandbox.py is an offline test harness with synthetic signed events, exact amount/currency verification and idempotent fulfillment. Its HMAC is a test protocol, NOT a real payment-provider webhook specification. The tests create temporary encrypted signing keys and SQLite databases; no real prices, customers or payments.

Before paid release:
- Select the seller entity, countries/currencies, payment provider and tax/refund requirements.
- Define prices and bundles, test provider checkout and verify its official webhook signature using its supported SDK. Obtain explicit approval before accepting live payments.
- Keep production issuer key and webhook secrets in a private service, separate from the public client and repo. Issue only after independently verified paid status and product mapping; support refunds, retries, recovery and customer privacy.
- Review licensing for all dependencies; sign Windows binaries and test on independent machines.
- Provide support/contact, privacy policy and terms based on the actual commercial operation.
- Measure product quality using unseen tasks across the seven teams; no claim of universal correctness or 35B support.

Do not deploy the sandbox harness as a public service.

## Stripe test-only adapter
stripe_test_adapter.py uses the Stripe Python SDK (commerce-requirements.txt). Only test keys and test sessions are accepted. The adapter creates a checkout session using an operator-configured eight-SKU price catalog, verifies raw-body webhook signatures using the official SDK, retrieves the session independently, verifies paid state, exact reference/amount/currency and the line item, then stores a signed test entitlement atomically. Repeated fulfillment is idempotent by session/order. No public HTTP endpoint, authenticated license retrieval, real account or provider test transaction has been configured. Tests mock network calls but use real SDK signature verification and real temporary signing keys. Never deploy this test adapter directly as a production service. For live integration review https://docs.stripe.com/checkout/fulfillment and https://docs.stripe.com/webhooks/signature. No production secret in the repo.
## Organic discovery
Public Portuguese and English pages, canonical and alternate language links, Open Graph metadata and project-path sitemap. GitHub Pages serves static pages only. Submit the sitemap through a verified search-console property if the owner chooses; do not claim indexing. Start with useful, honest demos and beta feedback in communities that allow self-promotion. No tracking pixels, paid ad spend or automated posting.

## Authenticated test fulfillment
private_test_service.py exposes only an ephemeral loopback HTTP test server. An administrator bearer token protects order creation; each order receives a separate 256-bit random claim token, stored only as a SHA-256 digest. The customer claim endpoint returns pending until the verified test session is fulfilled, then returns the signed entitlement. No tokens in URL or application logs; response caching disabled. Exact loopback Host and absent Origin required. Test server is not left running. Integration tests use real local HTTP, Stripe SDK signature verification and temporary Ed25519 keys, with Stripe API calls mocked; they import the resulting license into the activation service and reject a nonpurchased team. No real provider transaction or public endpoint.
Remaining gates: actual test-account connection, payment provider sandbox end-to-end, TLS/private hosting, authenticated recovery and delivery (including lost-token handling), abuse limits, secure database backups, issuer key management, refunds/revocation, privacy and tax review. The loopback-only HTTP harness is NOT production-ready. No account, live payment, price or production key created.
External beta testing: see BETA-TESTING.md. No external participant recruited or independent machine results claimed.
