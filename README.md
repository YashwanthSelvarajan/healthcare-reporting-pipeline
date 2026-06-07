# Enterprise Healthcare Reporting Pipeline & ADS Layer

An end-to-end healthcare data engineering pipeline that extracts, transforms, validates, and loads RCM and claims data into an **Analytical Data Store (ADS) layer**, orchestrated with **Apache Airflow**.

---

## Tech Stack

| Layer | Tools |
|---|---|
| Orchestration | Apache Airflow (DAG authoring) |
| Transformation | Python, SQL, PL/SQL, Pandas |
| ADS Layer | Oracle SQL / BigQuery |
| API Integration | OpenAI API, REST Services |
| Validation & Testing | pytest, SQL validation checks |
| CI/CD | GitHub Actions |
| Reporting | Oracle APEX, Power BI |
| Version Control | Git |

---

## Project Structure

```
healthcare-reporting-pipeline/
├── dags/
│   └── healthcare_pipeline_dag.py   # Airflow DAG: extract → transform → validate → load ADS
├── sql/
│   └── transformations.sql          # ADS layer SQL: dedup, normalize, curated layer, KPI summary
├── tests/
│   └── test_pipeline.py             # Unit tests for RCM transformation and validation logic
├── .github/
│   └── workflows/
│       └── ci.yml                   # GitHub Actions CI: runs tests on every push
├── requirements.txt
└── README.md
```

---

## Pipeline Architecture

```
Raw Claims / RCM Data
        │
        ▼
[Airflow DAG] ──► Extract Healthcare Data
                          │
                          ▼
                  Transform & Apply RCM Business Rules
                  (normalize, deduplicate, derive KPIs)
                          │
                          ▼
                  Validate Data Integrity
                  (null checks, amount range, status values)
                          │
                          ▼
                  Load to ADS Layer (curated_claims table)
                          │
                          ▼
                  Oracle APEX / Power BI Dashboards
```

---

## KPIs Tracked

- **Claim Denial Rate** — % of claims denied per department/payer
- **RCM Collections** — Total billed vs collected by billing tier
- **Department-Level KPIs** — Claim volume, avg amount, outcome breakdown
- **Payer Mix Analysis** — Medicare vs Medicaid vs Private distribution

---

## How to Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run unit tests
```bash
pytest tests/test_pipeline.py -v
```

### 3. Run Airflow locally
```bash
airflow db init
airflow webserver --port 8080
airflow scheduler
```
Trigger `healthcare_reporting_pipeline` from the Airflow UI at `http://localhost:8080`.

---

## CI/CD

Every push to `main` or `develop` triggers GitHub Actions to:
1. Run all unit tests via `pytest`
2. Lint code via `flake8`

---

## Author

**Yashwanth Selvarajan**
[LinkedIn](https://www.linkedin.com/in/yashwanth-selvarajan) | [GitHub](https://github.com/YashwanthSelvarajan)
