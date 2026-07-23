# Architecture Description: Meridian Health Patient Records System (PRS)

## Overview

Meridian PRS is an on-premises-hosted (with a DR site in a co-located data
center) electronic health record (EHR) system used by a regional hospital
network (6 hospitals, ~30 clinics). Unlike a modern microservices system,
PRS is a large, long-lived **Java monolith** (deployed since 2014, still
actively maintained) integrated with dozens of external clinical systems via
**HL7v2** and a newer **FHIR R4** API layer added in 2022. This is
intentionally a very different architectural style from a cloud-native
system, to exercise the assessment tool against legacy/hybrid environments.

## Compliance Scope

- **HIPAA** (Security Rule + Privacy Rule) — the system is the primary
  system of record for Protected Health Information (PHI) across the
  network.
- **HITECH** breach notification requirements apply.
- **21 CFR Part 11** applies to the subset of functionality used for
  clinical trial data capture at the network's research hospital.
- State-level medical records retention laws (7–10 years depending on
  record type) govern the archival tier.

## Components

- **PRS Core Application**: Monolithic Java (Spring) application running on
  WebLogic, deployed across 4 on-prem application servers behind an F5 load
  balancer. Handles patient demographics, encounters, orders, results,
  clinical notes, and billing codes.
- **Primary Database**: Oracle RAC cluster (on-prem), single schema
  containing all clinical data. Row-level security is NOT implemented at
  the DB layer — access control is enforced entirely in the application
  tier via role-based permissions (Physician, Nurse, Billing, Records-Clerk,
  Admin).
- **HL7v2 Interface Engine**: A message broker (Mirth Connect) that receives
  HL7v2 ADT (Admit/Discharge/Transfer), ORU (Observation Results), and DFT
  (billing) messages from ~40 external systems: lab analyzers, radiology
  PACS, pharmacy dispensing systems, and affiliated clinic EHRs. Messages
  are transformed and written into the PRS Oracle database via a batch
  ingestion job that runs every 5 minutes.
- **FHIR API Gateway**: A newer Node.js service exposing a subset of patient
  data as FHIR R4 resources, used by a patient-facing mobile app and by two
  contracted telehealth vendors. Authenticates via SMART-on-FHIR OAuth2.
- **Patient Portal**: Public-facing web app (separate from PRS Core) where
  patients view results and message providers. Talks only to the FHIR API
  Gateway, never directly to PRS Core or the Oracle database.
- **Reporting Data Warehouse**: A nightly ETL job (Informatica) copies
  de-identified aggregates from the Oracle primary into a separate SQL
  Server warehouse for population-health reporting. De-identification is
  applied via a hashing script maintained by a single senior DBA — no
  independent verification of the de-identification logic exists.
- **Print/Fax Gateway**: Many affiliated clinics still receive referrals and
  results via fax; an on-prem fax server (RightFax) integrates with PRS
  Core to auto-print/fax discharge summaries. Faxes are stored as PDFs on a
  local file share for 30 days before purge.
- **Backup/DR**: Nightly Oracle RMAN backups replicated to a co-located DR
  site over a site-to-site VPN; DR site can be activated within an RTO of 4
  hours.
- **Remote Access**: A small number of physicians access PRS Core remotely
  via Citrix VDI (published desktop), which is the only sanctioned remote
  access path — no direct VPN access to the application tier exists for
  clinical users.

## Data Flows (summary)

1. External lab analyzer generates a result → HL7v2 ORU message → Mirth
   Connect → transformed → written to Oracle via batch job (up to 5-minute
   delay).
2. Physician logs into PRS Core via hospital workstation (or Citrix VDI
   remotely) → views/enters clinical notes → written directly to Oracle.
3. Nightly ETL job reads Oracle → de-identifies → loads Reporting Data
   Warehouse.
4. Patient opens mobile app → authenticates via SMART-on-FHIR → FHIR API
   Gateway queries a **read replica** of a subset of Oracle tables → returns
   FHIR resources.
5. Discharge summary generated in PRS Core → routed to Print/Fax Gateway →
   faxed to referring clinic → PDF retained on file share for 30 days.

## Trust Boundaries

- Hospital internal network ↔ PRS Core (trusted, but flat — limited network
  segmentation between clinical workstations and application servers).
- External HL7v2 senders (lab/pharmacy/radiology systems) ↔ Mirth Connect
  (semi-trusted, mostly site-to-site VPN or dedicated leased lines, a few
  older analyzer interfaces still use unencrypted MLLP over the internal
  network only).
- Public internet ↔ Patient Portal / FHIR API Gateway (untrusted → trusted,
  OAuth2-gated).
- PRS Core ↔ Reporting Data Warehouse (trusted internal, but the
  de-identification step is the actual security boundary protecting patient
  privacy in the warehouse).
- Fax Gateway ↔ external clinics (semi-trusted, PSTN fax lines — no
  encryption in transit by nature of the fax protocol).

## Known Open Questions (intentionally left for the assessor)

- Since the Oracle database has no row-level security, what compensating
  control prevents a compromised application-tier credential from reading
  all patients' data regardless of the accessing user's role?
- Are the older HL7v2 analyzer interfaces using unencrypted MLLP isolated on
  a segmented VLAN, or do they share a broadcast domain with general
  hospital workstations?
- Is the de-identification hashing logic in the ETL job independently
  reviewed, or does it rely solely on one DBA's implementation?
- What is the actual tested RTO/RPO for the DR site, and when was it last
  tested with a full failover drill?
