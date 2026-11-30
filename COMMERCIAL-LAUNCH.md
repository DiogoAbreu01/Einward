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
