# Architecture Description: FleetPulse IoT Telemetry Platform

## Overview

FleetPulse is a B2B SaaS platform that ingests real-time telemetry (GPS
location, engine diagnostics, fuel level, driver-behavior events) from
~85,000 commercial vehicle tracking units across long-haul trucking
customers, and provides fleet operators a dashboard and alerting system.
This is an IoT/edge-heavy architecture, distinct from the prior two
scenarios' web-application patterns.

## Compliance Scope

- No PCI/HIPAA scope — the platform does not process payment or health data
  directly (billing is handled by a separate internal finance system out of
  scope for this assessment).
- **SOC 2 Type II** is required by enterprise trucking customers.
- Several customers are federal contractors, so **CMMC Level 2** controls
  apply to the subset of infrastructure handling their fleet data
  (segregated tenancy).
- Driver-behavior data (harsh braking, speeding events tied to a driver ID)
  is subject to state-level employee-monitoring disclosure laws.

## Components

- **Vehicle Tracking Unit (VTU)**: Hardware device installed in each
  vehicle, connects via cellular (LTE-M) modem. Publishes telemetry over
  **MQTT** (TLS) to the ingestion tier every 10 seconds, and buffers up to 6
  hours of data locally (SD card) if connectivity is lost, replaying on
  reconnect.
- **Device Provisioning Service**: Issues per-device X.509 certificates
  during factory provisioning; certs are used for MQTT client
  authentication. Certificate revocation list (CRL) is checked by the MQTT
  broker on connect.
- **MQTT Broker Cluster**: Self-hosted EMQX cluster (3 nodes) behind a
  network load balancer, terminating TLS 1.2 from ~85,000 concurrent device
  connections. Publishes validated messages onto a Kafka topic.
- **Ingestion/Validation Service**: Kafka consumer that validates message
  schema, deduplicates (VTUs sometimes replay buffered data), and enriches
  with reverse-geocoding, then writes to the time-series store and
  re-publishes normalized events to downstream topics.
- **Time-Series Database**: Self-hosted TimescaleDB cluster storing raw
  telemetry (location, speed, engine codes) partitioned by tenant, retained
  90 days hot / 2 years cold (S3-compatible object storage via TimescaleDB's
  tiering).
- **Alerting Engine**: Stream-processes normalized events (Kafka Streams)
  against per-tenant rule sets (e.g. "geofence exit", "harsh braking
  threshold") and pushes alerts to the Notification Service.
- **Tenant Dashboard API**: GraphQL API serving the web dashboard; enforces
  tenant isolation via a `tenant_id` claim in the customer's JWT, checked on
  every query resolver.
- **Web Dashboard**: React SPA used by fleet operators to view live vehicle
  positions on a map, review driver-behavior reports, and configure alert
  rules.
- **Notification Service**: Sends push/email/SMS alerts; also posts to
  customer-configured webhooks (a per-tenant outbound integration point).
- **CMMC-Segregated Tenancy**: For federal-contractor customers, telemetry
  is routed through a **separate, network-isolated** ingestion path (
  dedicated Kafka topics, dedicated TimescaleDB tablespace, separate IAM
  roles) rather than sharing infrastructure with standard commercial
  tenants.
- **Firmware Update Service**: Pushes signed firmware updates to VTUs
  over-the-air (OTA) via a dedicated MQTT topic; devices verify the
  signature before applying.

## Data Flows (summary)

1. VTU collects sensor data → publishes over MQTT (mTLS, device cert) →
   MQTT Broker Cluster.
2. Broker forwards to Kafka → Ingestion/Validation Service dedupes/enriches
   → writes to TimescaleDB, republishes normalized event.
3. Alerting Engine consumes normalized events → evaluates tenant rules →
   triggers Notification Service (push/email/SMS/webhook).
4. Fleet operator opens Web Dashboard → authenticates (Auth0) → Tenant
   Dashboard API (GraphQL) queries TimescaleDB scoped by `tenant_id`.
5. Firmware Update Service pushes signed OTA update → VTU verifies signature
   → applies update → reports new firmware version on next telemetry
   publish.
6. Federal-contractor tenant telemetry flows through the CMMC-segregated
   path end-to-end, never touching shared Kafka topics or the shared
   TimescaleDB tablespace.

## Trust Boundaries

- Cellular network / public internet ↔ MQTT Broker Cluster (untrusted →
  semi-trusted, mTLS device-certificate authenticated).
- MQTT Broker Cluster ↔ internal Kafka/processing tier (trusted internal
  network).
- Standard tenant data plane ↔ CMMC-segregated tenant data plane (hard
  isolation boundary — no shared compute, network, or storage).
- Web Dashboard ↔ Tenant Dashboard API (semi-trusted, JWT + tenant-scoped
  authorization).
- Notification Service ↔ customer-configured webhooks (trusted platform →
  untrusted/variable third-party endpoints, SSRF risk surface).
- Firmware Update Service ↔ VTU fleet (trusted platform → physically
  distributed untrusted devices; device compromise is an accepted residual
  risk mitigated by signature verification).

## Known Open Questions (intentionally left for the assessor)

- What prevents a compromised or cloned VTU certificate from publishing
  spoofed telemetry for another vehicle in the same tenant (or a different
  tenant, if the broker's ACLs are misconfigured)?
- How is the CMMC-segregated tenancy boundary enforced at the network layer
  (VPC/VLAN segmentation) versus only at the application/IAM layer?
- What SSRF protections exist on the customer-configured webhook feature in
  the Notification Service?
- Is there a maximum retry/replay window enforced for buffered VTU data, to
  prevent a very-stale device from injecting old data as if it were current?
