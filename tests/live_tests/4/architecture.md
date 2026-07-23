# Architecture Description: Ledgerly Payment Processing API

## Overview

Ledgerly is a payments infrastructure company providing a merchant-facing
API and SDKs that let SaaS platforms embed payment acceptance (cards, ACH,
and wallet payments) directly into their products. Unlike Aurora Commerce
(scenario 1), which is a *merchant* consuming a payment processor, Ledgerly
**is** the payment processor — it directly stores tokenized card data,
performs its own fraud scoring, and settles funds. This puts significantly
more of the cardholder data environment (CDE) in scope compared to the
other scenarios.

## Compliance Scope

- **PCI-DSS Level 1 Service Provider** (highest tier — processes >6M
  transactions/year across all merchants). Full PCI-DSS v4.0 requirements
  apply, including quarterly ASV scans and an annual on-site QSA audit.
- **SOC 1 Type II** (for merchants relying on Ledgerly for financial
  statement assertions).
- Money-transmitter licensing / **NACHA** operating rules apply to the ACH
  rail.
- **GLBA** Safeguards Rule applies to nonpublic personal financial
  information collected during merchant underwriting (KYC/KYB).

## Components

- **Public API Gateway**: Kong Gateway cluster, terminates TLS 1.3 only.
  All merchant API calls are authenticated via API key + HMAC request
  signing (prevents replay/tampering even over TLS).
- **Tokenization Service**: The only component permitted to touch raw PANs.
  Runs in a dedicated, network-isolated segment (the actual CDE per PCI
  scoping). Encrypts PANs with format-preserving encryption, stores
  ciphertext in a dedicated HSM-backed vault (AWS CloudHSM), and returns an
  opaque token to all other services. All other services operate only on
  tokens.
- **Card Network Connector**: The only other component inside the CDE
  boundary — communicates with card networks (Visa/Mastercard) and
  acquiring banks over dedicated, encrypted leased-line connections for
  authorization requests, using the token to look up the real PAN from the
  Tokenization Service just-in-time per transaction (PAN never persists
  outside Tokenization Service).
- **Fraud Scoring Service**: Real-time ML-based risk scoring, operates
  entirely on tokens + transaction metadata (amount, merchant, device
  fingerprint) — has no PAN access, sits outside the CDE.
- **Ledger Service**: The system of record for every financial movement
  (authorizations, captures, refunds, chargebacks, settlement). Uses an
  append-only double-entry ledger model; no row is ever updated or deleted,
  only new entries appended, to preserve a full audit trail.
- **Settlement Batch Service**: Nightly job that aggregates captured
  transactions, initiates ACH payouts to merchant bank accounts via a
  banking-as-a-service partner (uses tokens, not PANs).
- **Merchant Dashboard & Underwriting Service**: Where merchants sign up,
  submit KYB documentation (business registration, beneficial ownership),
  and view transaction reports. Stores KYB documents in an encrypted S3
  bucket with object-level access logging.
- **Webhook Dispatcher**: Notifies merchant systems of transaction events
  (authorized, captured, refunded, disputed) via signed outbound webhooks
  (HMAC signature merchants can verify).
- **Internal Ops Console**: Used by Ledgerly's own risk/support team to
  investigate disputes and manually review flagged transactions. Access
  requires hardware security key (FIDO2) MFA and is fully session-recorded.
- **Key Management**: AWS CloudHSM cluster (FIPS 140-2 Level 3) holds the
  PAN encryption keys; key ceremony for HSM key generation requires two
  authorized officers (dual control), documented and witnessed.

## Data Flows (summary)

1. Merchant's checkout page collects card details client-side using
   Ledgerly's hosted-fields SDK (an iframe served from Ledgerly's own
   domain) → posts directly to the Tokenization Service over TLS →
   Tokenization Service returns a token to the merchant's page (PAN never
   transits the merchant's own servers or JS).
2. Merchant's backend calls Ledgerly's Public API with the token to
   authorize a charge → API Gateway → Fraud Scoring Service (token +
   metadata) → if approved, Card Network Connector retrieves PAN
   just-in-time from Tokenization Service → sends authorization request to
   card network → response flows back.
3. Approved authorization → Ledger Service records a pending entry →
   Webhook Dispatcher notifies merchant.
4. Nightly, Settlement Batch Service reads captured Ledger entries →
   initiates ACH payout via banking partner → records settlement entries in
   Ledger.
5. Support engineer investigates a dispute via Internal Ops Console →
   queries Ledger Service (token-scoped, no raw PAN visible) → session
   fully recorded for audit.

## Trust Boundaries

- Merchant's website ↔ Ledgerly hosted-fields iframe (merchant is
  untrusted from a card-data perspective; the iframe's separate-origin
  sandboxing IS the trust boundary preventing merchant JS from touching card
  data).
- Public API Gateway ↔ internal services (semi-trusted → trusted, HMAC +
  API key).
- **The CDE boundary**: Tokenization Service + Card Network Connector +
  CloudHSM are network-isolated (dedicated VPC, no direct route from any
  other internal service) — this is the hardest trust boundary in the
  system and the primary PCI-DSS scoping boundary.
- Ledgerly ↔ card networks / acquiring banks (trusted, dedicated
  encrypted leased lines, mutually authenticated).
- Ledgerly ↔ banking-as-a-service settlement partner (trusted third party,
  token-based, contractually bound by NACHA rules).
- Webhook Dispatcher ↔ merchant webhook endpoints (trusted platform →
  untrusted/variable merchant infrastructure; signature verification is the
  merchant's responsibility, but Ledgerly must guard against SSRF when
  dispatching to merchant-supplied URLs).

## Known Open Questions (intentionally left for the assessor)

- Is network isolation of the CDE (Tokenization Service + Card Network
  Connector) enforced at the VPC/security-group layer with a documented,
  periodically-reviewed allow-list, or does it rely on application-layer
  controls alone?
- What is the dual-control process's actual enforcement mechanism for HSM
  key ceremonies — is it a technical control (e.g. Shamir's Secret Sharing)
  or a purely procedural/witnessed one?
- How does the Webhook Dispatcher prevent SSRF when merchants configure
  arbitrary webhook URLs (e.g. pointing at internal Ledgerly infrastructure
  or cloud metadata endpoints)?
- Is the Fraud Scoring Service's "no PAN access" boundary enforced at the
  network layer, or could a misconfigured token/PAN lookup accidentally
  leak PAN data into fraud-scoring logs?
