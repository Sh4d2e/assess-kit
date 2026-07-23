# Architecture Description: Prism Analytics Platform

## Overview

Prism is a multi-tenant B2B SaaS product-analytics platform (comparable to
a Mixpanel/Amplitude competitor): customer engineering teams integrate a
client-side SDK into their own web/mobile apps, which streams user-behavior
events into Prism; Prism's platform lets those customers build funnels,
retention curves, and cohort dashboards. The architecture is Kubernetes-
native with heavy use of managed streaming infrastructure, distinct from the
prior four scenarios' patterns (VM-based microservices, legacy monolith,
IoT/MQTT, and a hardened financial CDE).

## Compliance Scope

- **SOC 2 Type II** — the primary compliance driver; nearly all enterprise
  customers require it before signing.
- **GDPR** — many customers are EU-based or serve EU end users; Prism acts
  as a data **processor** on behalf of its customers (the data
  controllers), which are the ones collecting their end-users' behavioral
  data.
- No PCI/HIPAA scope. However, several customers occasionally send PII
  (email addresses, user IDs) as event properties despite contractual terms
  discouraging it — this is a known, accepted risk documented in the
  Data Processing Agreement, not something Prism technically prevents.
- **ISO 27001** certification is in progress (target: next fiscal year).

## Components

- **Client SDKs** (JS, iOS, Android): Batch and send behavioral events to
  Prism's ingestion endpoint. Each event is stamped with a per-customer
  **write-key** (not a secret in the traditional sense — it's designed to
  be embedded in public client-side code — write-only, cannot read data).
- **Ingestion API**: A Kubernetes-deployed Go service (horizontally
  autoscaled, fronted by an AWS ALB) that validates the write-key, applies
  basic schema/size checks, and publishes raw events to a Kafka topic
  partitioned by `tenant_id`.
- **Kafka (MSK)**: Managed Kafka cluster; the raw-events topic retains data
  for 7 days before compaction; a separate `dead-letter` topic captures
  malformed events for later inspection.
- **Stream Processing (Flink)**: Consumes raw events, performs
  deduplication (SDKs sometimes double-send during retries), enriches with
  geo-IP and user-agent parsing, and writes to two destinations: a hot-path
  ClickHouse cluster (for near-real-time dashboards) and a cold-path S3
  data lake (Parquet, partitioned by tenant and date) for long-term
  analytical queries via Athena.
- **ClickHouse Cluster**: Multi-tenant, single shared cluster with
  **row-level tenant isolation enforced via ClickHouse's row policies**
  keyed on `tenant_id` — not physically separate databases per tenant.
- **Query API**: GraphQL API (Kubernetes, Node.js) that the dashboard UI
  calls; every resolver injects the authenticated user's `tenant_id` into
  the underlying ClickHouse row-policy context — this is the primary
  tenant-isolation enforcement point for read access.
- **Dashboard UI**: React SPA; customer users authenticate via
  email/password or SSO (SAML, offered to enterprise-tier customers only).
- **Data Deletion Service**: Handles GDPR right-to-erasure requests —
  tombstones records in ClickHouse and issues a rewrite job against the
  affected S3 Parquet partitions (S3 objects are technically immutable, so
  "deletion" is actually a full partition rewrite excluding the erased
  records, run as an async Spark job with a target SLA of 30 days).
- **Customer Data Export**: A scheduled job (per-customer configurable) that
  pushes a copy of that customer's raw events to a customer-owned S3 bucket
  or Snowflake instance, authenticated via a customer-supplied IAM role ARN
  (cross-account access) or Snowflake credentials stored in a secrets
  manager.
- **Internal Admin Tool**: Kubernetes-internal-only (no public ingress)
  React app used by Prism's own support engineers to look up tenant
  configuration and, when authorized by a support ticket, query a specific
  tenant's data for troubleshooting — bypasses the normal Query API's
  tenant-scoping UI but still executes queries scoped to a single
  `tenant_id` at a time (never a cross-tenant query).
- **Secrets Manager**: AWS Secrets Manager holds customer Snowflake
  credentials, cross-account IAM trust policies, and internal service
  credentials; accessed via IRSA (IAM Roles for Service Accounts) — no
  static AWS keys stored in any pod.

## Data Flows (summary)

1. End-user (of a Prism customer's app) triggers an event → Customer's app
   → Client SDK → Ingestion API (write-key validated) → Kafka raw-events
   topic.
2. Flink job consumes → dedupes/enriches → writes to ClickHouse (hot) and
   S3 (cold).
3. Prism customer's analyst opens Dashboard UI → authenticates (SSO or
   password) → Query API → ClickHouse (row-policy scoped to their
   `tenant_id`).
4. GDPR erasure request received → Data Deletion Service tombstones
   ClickHouse rows immediately, queues async Spark rewrite job for the
   affected S3 partitions (30-day SLA).
5. Customer with Data Export configured → scheduled job assumes
   customer-supplied cross-account IAM role (or uses stored Snowflake
   creds) → pushes that customer's own data only.
6. Support engineer, with an open ticket, uses Internal Admin Tool → scoped
   single-tenant query for troubleshooting.

## Trust Boundaries

- Customer's end-user's device ↔ Client SDK (untrusted — write-only key,
  no read capability, so a leaked write-key can only inject fake events,
  not exfiltrate data).
- Public internet ↔ Ingestion API (untrusted → semi-trusted, write-key
  validated but not strongly authenticated in the cryptographic sense).
- Tenant A's data plane ↔ Tenant B's data plane (**logical** isolation only
  within the shared ClickHouse cluster and shared Kafka/S3 infrastructure —
  no physical/network separation between tenants).
- Query API ↔ ClickHouse (trusted internal, row-policy is the actual
  tenant-isolation control — a bug here is a cross-tenant data leak, not
  just an authorization bug).
- Prism platform ↔ customer-supplied cross-account IAM roles / Snowflake
  credentials (trusted platform reaching into customer-owned, semi-trusted
  external accounts — least-privilege of the assumed role is the
  customer's responsibility to configure correctly, but Prism controls what
  permissions it *requests*).
- Internal Admin Tool ↔ ClickHouse (trusted internal, bypasses the public
  Query API's UI-level scoping but still enforces single-tenant query
  scoping in its own backend logic — a separate code path from the Query
  API that must independently maintain the same isolation guarantee).

## Known Open Questions (intentionally left for the assessor)

- Given that tenant isolation in ClickHouse is enforced entirely by
  row-policy logic (not physical separation), what testing exists to catch
  a regression that removes or weakens a row policy?
- Does the Internal Admin Tool's "single-tenant at a time" query scoping
  share the same enforcement code path as the public Query API, or is it a
  separately-implemented control that could drift out of sync?
- What prevents the async S3 Parquet rewrite job (for GDPR erasure) from
  being interrupted mid-rewrite in a way that leaves both old and new
  partition data present, effectively failing the erasure silently?
- Since customers occasionally send PII as event properties against
  contractual terms, does Prism have any technical detection for this (e.g.
  pattern-matching on ingested event properties), or is it purely a
  contractual/accepted-risk posture with zero technical enforcement?
