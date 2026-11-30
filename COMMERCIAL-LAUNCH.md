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
