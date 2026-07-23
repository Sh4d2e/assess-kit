# Architecture Description: Aurora Commerce Platform

## Overview

Aurora Commerce is a cloud-native, multi-region e-commerce platform handling
product catalog, checkout, and order fulfillment for a mid-size retailer
(~2M monthly active users, ~40,000 orders/day at peak). The platform is built
as a set of independently deployable microservices running on AWS, fronted
by a public API gateway and a CDN-served single-page web/mobile client.

## Compliance Scope

- **PCI-DSS** (SAQ D) — the platform directly handles cardholder data during
  checkout before tokenizing it via a third-party payment processor.
- **SOC 2 Type II** — required by enterprise partners who list products on
  the marketplace.
- CCPA/GDPR data-subject request handling is in scope for the Customer
  Profile Service (EU and California customers).

## Components

- **Edge / CDN**: CloudFront distribution serving the React SPA and static
  assets; WAF rules attached for basic OWASP Top 10 filtering.
- **API Gateway**: AWS API Gateway (REST) terminating TLS 1.2+, routing to
  backend microservices via VPC Link. Enforces JWT validation (issued by the
  Auth Service) and per-client rate limiting.
- **Auth Service**: Issues short-lived JWTs (15 min) + refresh tokens.
  Backed by Cognito user pools for customer identities; a separate internal
  OAuth2 client-credentials flow is used for service-to-service calls.
- **Catalog Service**: Owns product/SKU/inventory data. Reads from a
  read-replica of the primary Postgres instance; writes go through an
  internal admin API only accessible from the corporate VPN.
- **Checkout Service**: Orchestrates cart validation, tax calculation (calls
  a third-party tax API), and initiates payment. Never persists raw card
  data — collects it via an embedded iframe from the payment processor
  (Stripe) so card PANs never touch Aurora's own servers.
- **Order Service**: Owns order state machine (placed → paid → fulfilled →
  shipped). Publishes order-lifecycle events to an internal event bus.
- **Fulfillment Worker**: Consumes order events from SQS, calls third-party
  warehouse management system (WMS) APIs to trigger picking/packing.
- **Customer Profile Service**: Stores PII (name, address, email, phone,
  order history references). Subject to GDPR/CCPA erasure requests.
- **Notification Service**: Sends transactional email/SMS via SES/SNS based
  on order-lifecycle events.
- **Event Bus**: Amazon EventBridge + SQS/SNS fan-out between services.
- **Primary Datastore**: Aurora PostgreSQL (Multi-AZ), one logical database
  per service (Catalog, Order, Customer Profile) with strict IAM-scoped DB
  credentials per service.
- **Admin Console**: Internal React app, accessible only via corporate VPN +
  SSO (Okta), used by merchandising and support staff. Support staff have a
  "masked PII" view; only a small break-glass admin role can see unmasked
  customer PII, and that access is logged.
- **Observability Stack**: CloudWatch Logs/Metrics + a self-hosted Grafana
  instance; no customer PII is intentionally logged, but request bodies are
  captured at DEBUG level in non-prod environments only.

## Data Flows (summary)

1. Customer browses catalog → CDN/API Gateway → Catalog Service → read
   replica.
2. Customer logs in → Auth Service issues JWT → stored in browser
   `httpOnly` cookie.
3. Customer checks out → Checkout Service → Stripe iframe collects card →
   Stripe returns a payment token → Checkout Service submits token to
   Stripe's charge API server-side → Order Service creates order record.
4. Order Service emits `order.placed` event → Fulfillment Worker and
   Notification Service consume independently.
5. Support staff access Customer Profile Service through Admin Console via
   VPN + SSO; all reads/writes are audit-logged with actor identity.

## Trust Boundaries

- Public internet ↔ CDN/WAF (untrusted → semi-trusted).
- CDN/WAF ↔ API Gateway (semi-trusted → trusted perimeter).
- API Gateway ↔ internal microservices (trusted VPC, mTLS between gateway
  and services).
- Aurora platform ↔ Stripe (trusted third party, PCI-compliant boundary —
  card data never enters Aurora's trust boundary).
- Aurora platform ↔ third-party WMS and tax APIs (semi-trusted third
  parties, outbound only, API-key authenticated).
- Corporate VPN ↔ Admin Console (internal trusted, SSO-gated).

## Known Open Questions (intentionally left for the assessor)

- Is the Stripe iframe integration validated to never allow card data to
  transit through Aurora's own JS bundle (e.g. via a compromised
  dependency)?
- What is the credential rotation policy for the per-service IAM database
  roles?
- Are DEBUG-level request-body logs in non-prod ever backfilled with
  production data (e.g. via anonymization scripts that could fail silently)?
