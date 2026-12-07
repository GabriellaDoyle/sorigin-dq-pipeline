# S.Origin Customer Data Quality Pipeline

A medallion-architecture (**Bronze → Silver → Gold**) data quality pipeline and
dashboard for the free-text customer registration data collected at SAP NOW
events. Built for the **DT502 Data Solutions Architecture** module as a proof of
concept, and designed to deploy to the **SAP Business Technology Platform (BTP)**
Cloud Foundry runtime.

> **Problem it solves:** registration data was captured through free-text fields
> only, producing inconsistent phone formats, invalid names, encoding errors and
> incomplete records. This pipeline ingests that raw data, assesses it against
> the DAMA quality dimensions, auto-remediates what it safely can, and
> quarantines records that need manual review.

---

## Architecture

```mermaid
flowchart LR
    A["Raw CSV<br/>(free-text iPad form)"] --> B["Bronze<br/>ingest.py<br/>raw, untouched"]
    B --> C["Quality assessment<br/>quality.py<br/>DAMA dimensions"]
    C --> D["Silver<br/>clean.py<br/>standardise + validate"]
    D --> E{"Blocking<br/>issue?"}
    E -->|"No"| F["Gold<br/>business-ready CSV"]
    E -->|"Yes"| G["Quarantine<br/>manual review"]
    F --> H["Streamlit dashboard<br/>app.py (serving layer)"]
    G --> H
```

| Layer | Module | Responsibility |
|-------|--------|----------------|
| **Bronze** | `pipeline/ingest.py` | Load raw CSV exactly as collected; assign lineage id |
| **Assessment** | `pipeline/quality.py` | Score each record against DAMA dimensions |
| **Silver** | `pipeline/clean.py` | Standardise phones (E.164), split names, clean addresses |
| **Gold** | `pipeline/publish.py` | Emit conformed records + quarantine + quality report |
| **Serving** | `app.py` | SAP-branded Streamlit dashboard |

---

## Data quality rules (DAMA-DMBOK dimensions)

| Dimension | Rule | Example caught | Auto-fix? |
|-----------|------|----------------|-----------|
| Completeness | Name must be more than an initial | `G. Hunter` | No → quarantine |
| Validity (name) | No digits / symbols in name | `Bryan Burton#`, `Montgome5ry` | Yes (stripped) |
| Validity (phone) | Correct digit count per region | `+4405034070899` | No → quarantine |
| Validity (address) | No encoding-error characters | `??????? Forest` | No → quarantine |
| Consistency | Phone stored in canonical E.164 | `+44 6191 815 367` | Yes (normalised) |
| Uniqueness | No duplicate (name, phone) | — | Yes (flagged) |

**Blocking** issues (completeness, phone validity, address encoding) send a record
to quarantine — the pipeline will not invent a missing name or guess a malformed
number. **Remediable** issues (consistency, name symbols) are fixed automatically
in the Silver layer.

---

## Run locally

```bash
pip install -r requirements.txt

# Run the full pipeline (writes to ./output)
python run_pipeline.py

# Launch the dashboard
streamlit run app.py
```

## Deploy to SAP BTP (Cloud Foundry)

```bash
cf login -a https://api.cf.eu10.hana.ondemand.com -o <org> -s <space>
cf push        # reads manifest.yml + requirements.txt
```

Infrastructure is provisioned as code via the SAP BTP Terraform provider
(see `terraform/main.tf`).

## Continuous integration

`.github/workflows/ci.yml` runs the pipeline smoke test on every push and pull
request and verifies the Gold output is produced before any deployment.

---

## Repository structure

```
sorigin-dq-pipeline/
├── app.py                  # Streamlit dashboard (serving layer)
├── run_pipeline.py         # CLI entry point (Bronze -> Gold)
├── make_preview.py         # Generates a static dashboard preview image
├── requirements.txt
├── runtime.txt
├── manifest.yml            # SAP BTP Cloud Foundry deployment
├── pipeline/
│   ├── ingest.py           # Bronze
│   ├── quality.py          # DAMA quality assessment
│   ├── clean.py            # Silver
│   └── publish.py          # Gold
├── terraform/
│   └── main.tf             # IaC: BTP subaccount + Cloud Foundry
├── data/
│   └── raw_customer_data.csv
└── .github/workflows/ci.yml
```

## References

- Databricks (2020) *What is a lakehouse?* (medallion architecture).
- Henderson, D. and Earley, S. (2017) *DAMA-DMBOK: Data Management Body of
  Knowledge.* 2nd edn. New Jersey: Technics Publications.

*SAP Internal · DT502 Data Solutions Architecture · Proof of Concept*
