# NS Delay + Weather Pipeline

A medallion-architecture data pipeline that ingests Dutch train delay data (NS API)
and weather data (KNMI API), progressively cleans and tests it, and produces
business-ready marts answering: does weather correlate with train delays, by
route and by day?

## Why this structure

Each folder maps to one layer of responsibility. Nothing in here is decorative —
if a folder doesn't earn its place, it's not included.

```
ns-weather-pipeline/
├── ingestion/          # BRONZE layer: raw, untouched pulls from NS + KNMI APIs
├── dbt_project/        # SILVER + GOLD layers: cleaning, testing, business marts
│   └── models/
│       ├── staging/    # 1:1 with bronze, light typing/renaming only
│       ├── silver/     # cleaned, tested, deduplicated
│       └── gold/       # joined + aggregated, shaped around the business question
├── orchestration/       # glues ingestion -> dbt run -> dbt test into one pipeline
├── infra/               # Terraform: Azure resources as code, not portal clicks
├── tests/                # Python unit tests for ingestion logic
├── .github/workflows/    # CI: run dbt tests + python tests on every push
└── docs/                 # architecture notes or diagrams
```

## Build order (why this order)

1. **Bronze ingestion first** (`ingestion/`) — testable locally, no cloud dependency,
   and it's the foundation everything else reads from.
2. **dbt silver/gold models** — once bronze data exists to build against.
3. **Terraform** — once we know what actually needs to be provisioned (storage,
   compute, orchestration), instead of guessing resources up front.
4. **CI/CD** — once there's something worth testing on every push.

## Status

- [x] Repo scaffold
- [ ] Bronze ingestion (NS + KNMI clients)
- [ ] Idempotent write logic
- [ ] dbt staging + silver models
- [ ] dbt tests
- [ ] dbt gold models (delay-by-route-by-day joined with weather)
- [ ] Schema drift detection
- [ ] Terraform (Azure Storage + Data Factory or Functions)
- [ ] CI pipeline
- [ ] Power BI / Streamlit dashboard
