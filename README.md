# E-commerce Late Delivery Control Tower

![Tests](https://github.com/tanya-rajput/ecommerce-late-delivery-analyzer/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12%20%7C%203.13-0B0D10?logo=python&logoColor=58A6FF)
![SQLite](https://img.shields.io/badge/Database-SQLite-0B0D10?logo=sqlite&logoColor=8B949E)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-0B0D10?logo=streamlit&logoColor=E5534B)
![Plotly](https://img.shields.io/badge/Charts-Plotly-0B0D10?logo=plotly&logoColor=3FB950)
![Tests Passed](https://img.shields.io/badge/pytest-178%20passing-3FB950)
![License](https://img.shields.io/badge/Code%20License-MIT-58A6FF)

> **Turn messy multi-table order logs into a real operational Control Tower.**  
> Find out *how often* orders arrive late, *where* delays actually build up, *how* they hurt customer satisfaction and retention, and *what* operations should fix first.

An end-to-end **SQL + Python + Plotly + Streamlit** analytics product built with a **human-engineered dark operations cockpit** (`Inter` + `JetBrains Mono`, matte charcoal surfaces, hairline dividers, strict semantic color, monochrome SVG icons, and hidden framework chrome). Designed to be **country-agnostic** so new marketplaces and regional boundary files can be plugged in without rewriting the UI.

---

## Table of Contents
- [What Real-World Problem This Solves](#what-real-world-problem-this-solves)
- [Why Build This Again? What Makes It Stand Out](#why-build-this-again-what-makes-it-stand-out)
- [Verified Results (Sample Dataset: 96,470 Orders)](#verified-results-sample-dataset-96470-orders)
- [System Architecture & Diagrams](#system-architecture--diagrams)
- [How It Works (End-to-End Pipeline)](#how-it-works-end-to-end-pipeline)
- [What You Can Check & Explore](#what-you-can-check--explore)
- [How to Use It (Setup + 60-Second Tour)](#how-to-use-it-setup--60-second-tour)
- [Tech Stack & Why Each Tool Was Chosen](#tech-stack--why-each-tool-was-chosen)
- [Project Structure](#project-structure)
- [Security, Reliability & Honest Limitations](#security-reliability--honest-limitations)
- [Key Definitions](#key-definitions)
- [Deploy to Streamlit Community Cloud](#deploy-to-streamlit-community-cloud)
- [10 Interview Questions You Can Answer](#10-interview-questions-you-can-answer)
- [License & Data Attribution](#license--data-attribution)

---

## What Real-World Problem This Solves

In e-commerce, **late deliveries silently erode trust, ratings, and repeat business** — yet most teams only stare at a single monthly average (`"93% on time"`) inside messy spreadsheets. Averages hide the real operational story:

1. **Where is the failure coming from?** Is it one slow region, a handful of sellers, a specific product category, or one broken shipping lane?
2. **Which stage broke?** Did payment approval stall, did the seller take too long to hand the parcel over, or did carrier transit explode?
3. **Were promises unrealistic, or were carriers slow?** Comparing promised windows against actual delivery days separates bad forecasting from execution failures.
4. **What is the customer cost?** How strongly do delays line up with 1-star reviews and lower repeat-order rates?
5. **Can managers trust the numbers?** Raw CSVs contain duplicate rows, missing timestamps, negative prices, out-of-range review scores, and multi-item/multi-review joins that silently double-count revenue.

This Control Tower turns **99,441 raw orders** across **7 relational CSV tables** into one verified, audited, interactive operational console in seconds.

---

## Why Build This Again? What Makes It Stand Out

Plenty of portfolio projects load a single CSV into pandas, draw 3 default bar charts, and stop there. **This project was built like a real production operations tool**, not a notebook tutorial:

| Typical Tutorial Dashboard | This Control Tower |
|---|---|
| Default white theme, neon emojis, `Deploy` toolbar showing | **Bespoke dark operations cockpit** (`Inter` + `JetBrains Mono`, matte charcoal `#0B0D10`–`#151920`, hairline borders, monochrome SVG icons, hidden framework chrome) |
| Single flat chart dump with hardcoded/mock cards | **4-zone interactive cockpit** — clicking **Inspect** on any order, route, region, or seller dynamically updates the map, 4-stage timeline, and details drawer from live SQLite queries |
| Joins raw tables directly (silently double-counts multi-item orders & duplicate reviews) | **Pre-aggregated fact modeling** in SQL (`item_totals`, `first_item`, `latest_review` via `ROW_NUMBER()` *before* joining) + `order_links` + `DISTINCT` |
| Compares full timestamps (marks same-day deliveries as late against midnight promises) | **Exact calendar-day math** using `julianday(date(...))` with unit-tested `23:59:59` boundary proof |
| Overwrites DB directly (corrupts data on crash) | **Atomic `.tmp` build + integrity check + Python↔SQL parity check** — old DB stays untouched if anything fails |
| Depends on external map CDNs (breaks offline) | **Offline simplified regional GeoJSON (`179 KB`)** with pre-cached centroids/bounds, hover zoom/pan/reset, double-click reset, and graceful bar-chart fallback |
| Sends raw rows to an LLM and trusts whatever it replies | **Guarded Gemini AI brief** — totals only (zero IDs/rows), 5-call session cap, strict digit check rejecting hallucinated numbers, deterministic rule-based fallback |
| Untested happy-path code | **178 passing `pytest` tests + GitHub Actions CI** covering 0 orders, 1 order, 100% on-time, 100% late, negative promised windows, missing GeoJSON, XSS strings, SQL injection, CSV formula injection, and duplicate seller prefixes |
| Country-hardcoded titles and labels | **Country-agnostic architecture** — generic UI labels (`Control Tower`, `Regions`, `Routes`) ready to plug in additional countries |

---

## Verified Results (Sample Dataset: 96,470 Orders)

*Computed directly from `data/processed/delivery.db` with all filters reset (`2016-09-15` to `2018-08-29`).*

| Measure | Verified Value |
|---|---|
| Raw orders → Eligible delivered orders | **99,441 → 96,470** (`2,963` non-delivered, `8` missing delivery date) |
| On-time / Late | **93.2%** on time (`89,936`) · **6.8%** late (`6,534`) |
| Average / Median delay (late orders) | **10.6 days** / **7.0 days** |
| Order value affected (items) | **R\$985,924.34** *(freight: R\$164,967.79 · not money lost)* |
| Biggest stage bottleneck | **Carrier transit: +19.9 days** (`27.9d` late vs `8.0d` on time) |
| Promised vs Actual delivery | On-time: `24.5d` promised / `10.9d` actual · Late: `23.3d` promised / `33.9d` actual |
| Tight-window risk (`0–10d` vs `31+d` promise) | **10.5% late** (`413 / 3,945`) vs **5.0% late** (`985 / 19,872`) |
| Review score (On-time vs Late) | **4.29 / 5** (`89,443` reviewed) vs **2.27 / 5** (`6,381` reviewed) — **−2.02★ gap** |
| Repeat purchases (1st order outcome) | **3.0%** after on-time (`2,646 / 87,000`) vs **2.4%** after late (`155 / 6,350`) |
| Peak complete month | **2018-03** (`19.0%` late) |
| Worst seller state / customer state | **MA** (`19.0%` late, 389 orders) / **AL** (`21.4%` late, 397 orders) |
| Worst category (≥ 30 orders) | `furniture_mattress_and_upholstery` (`13.5%` late, 37 orders) |
| Worst major route (≥ 30 orders) | **PR → AL** (`30.6%` late, 36 orders) |

**Headline takeaway:** Late orders had almost the *same* promised window as on-time orders (`23.3d` vs `24.5d`), yet took **3× longer to arrive** (`33.9d` vs `10.9d`) — proving **carrier transit execution**, not just aggressive promises, drives the largest delay gap. Full write-up: [reports/findings.md](reports/findings.md).

---

## System Architecture & Diagrams

### 1. End-to-End Data & Application Pipeline

```mermaid
flowchart LR
    A["7 Raw CSV Files"] --> B["load_data.py (Schema & Encoding)"]
    B --> C["validate.py (Clean, Dedupe & Audit)"]
    C --> D["build_db.py (Atomic .tmp Build + Parity Check)"]
    D --> E["SQLite delivery.db (34.9 MB, Schema v2)"]
    E --> F["queries.py (Read-Only, Parameterized SQL)"]
    F --> G["Control Tower UI (Streamlit + Plotly)"]
    G --> H["Offline GeoJSON Map (179 KB)"]
    F --> I["ai_summary.py (Totals-Only Gemini + Digit Guardrail)"]
    F --> J["metrics.py (Safe CSV & Markdown Report Export)"]
```

### 2. SQLite Data Model (`delivery.db`, Schema v2)

```mermaid
erDiagram
    order_facts {
        TEXT order_id PK
        TEXT customer_unique_id
        TEXT customer_state
        TEXT main_seller_state
        TEXT main_category
        TEXT purchase_date
        TEXT purchase_month
        INTEGER weekday
        INTEGER days_late
        INTEGER is_late
        TEXT delay_bucket
        INTEGER extreme_flag
        INTEGER promised_days
        INTEGER actual_days
        REAL price
        REAL freight
        INTEGER review_score
        REAL approval_days
        REAL handover_days
        REAL transit_days
    }
    order_links {
        TEXT order_id FK
        TEXT seller_id
        TEXT seller_state
        TEXT category
    }
    quality {
        TEXT section
        TEXT name
        INTEGER value
    }
    meta {
        TEXT key PK
        TEXT value
    }
    order_facts ||--o{ order_links : "1 order to many items/sellers"
```

### 3. 4-Zone Control Tower Cockpit Layout

```mermaid
flowchart TB
    HDR["Top Control Header (Title, Live Order Count, Date Span, Filter Summary)"]
    HDR --> RAIL["Icon Rail (6 Pages)"]
    HDR --> Z1["Zone 1: Overview Queue (Modes, Risk Sparkline, Summary/List, Search, Sort, Inspect Cards)"]
    HDR --> Z2["Zone 2: Geospatial Network Map (Routes/Choropleth, Customer/Seller, Status Filter, Hover Zoom/Reset)"]
    HDR --> Z4["Zone 4: Details Inspector (Alert Banner, Category Donut, Metadata Grid, Promised vs Actual Bars)"]
    Z2 --> Z3["Zone 3: 4-Stage Delivery Timeline (Approval, Handover, Transit, Actual vs Promised Span)"]
    Z1 -. "Inspect click updates" .-> Z2
    Z1 -. "Inspect click updates" .-> Z3
    Z1 -. "Inspect click updates" .-> Z4
```

---

## How It Works (End-to-End Pipeline)

1. **Ingest (`src/load_data.py`):** Reads 7 raw CSVs as text first (preventing silent ID truncation/leading-zero loss), handles `utf-8-sig` and `latin-1`, validates required columns, and fails clearly on missing/empty/corrupt files.
2. **Clean & Audit (`src/validate.py`):** Trims whitespace, parses ISO-8601 dates, removes exact & primary-key duplicates, clears impossible values (negative prices/freight, review scores outside `1–5`), normalizes casing, and logs every exclusion under **exactly one reason** so counts always reconcile to total raw orders.
3. **Model & Atomic Build (`src/build_db.py`, `sql/01_schema.sql`, `sql/02_order_facts.sql`):** Computes `item_totals`, `first_item`, and `latest_review` *before* `LEFT JOIN`ing onto eligible orders so zero orders are dropped or double-counted. Stores `order_links` for accurate multi-seller/multi-category `DISTINCT` queries. Writes to `.tmp`, verifies Python↔SQL row counts and `PRAGMA integrity_check`, then swaps atomically with `os.replace`.
4. **Query Safely (`src/queries.py`, `sql/03..06_*.sql`):** Opens `delivery.db` strictly read-only (`?mode=ro`), checks `schema_version`, calculates incomplete months against *all* data (never filtered data), and binds every filter/search via `?` placeholders with allowlisted sort expressions and escaped `LIKE` wildcards.
5. **Render & Guard (`app/`, `src/metrics.py`, `src/ai_summary.py`):** Powers the responsive 4-zone cockpit plus 5 deep-dive pages, escapes every dynamic HTML string against XSS, prefixes spreadsheet formula characters (`=`, `+`, `-`, `@`) in CSV exports, and checks every numeric digit emitted by Gemini before showing an AI brief.

---

## What You Can Check & Explore

| Page | Key Checks & Interactions |
|---|---|
| **Control Tower (Overview)** | Switch **Orders / Routes / Regions / Sellers** modes; inspect risk count & stepped monthly sparkline; toggle **Summary / List**; live search by ID/state/category; sort by delay, value, or tightest promise; click **Inspect** to cross-filter the map, **4-stage Delivery Timeline**, and **Details** drawer; toggle **Routes / Choropleth**, **Customer / Seller** focus, **All / Delayed / On Time** status, and **Selected Entity / Dataset Avg** timeline |
| **Where It Fails** | Worst seller state, customer state, and category summary cards; tabbed offline choropleth map (with Customer/Seller toggle), Top-12 categories, route heatmap (`late %`, `orders`, `late orders` on hover), Top-25 sellers (disambiguated prefixes), and inline progress-bar tables |
| **Time Trends** | Peak complete month, peak weekday, bottleneck summary cards; monthly volume + late-% combo chart (incomplete months marked `✕`, overall average line); weekday risk chart; grouped stage comparison; promised-window risk curve (`<0`, `0–10`, `11–20`, `21–30`, `31+` days) |
| **Customer Impact** | On-time vs late average review scores, score gap, **1★–5★ stacked rating distribution**, delay-bucket score curve, and **repeat-purchase rate** by first-order delivery outcome (`customer_unique_id`) |
| **Data Quality** | Whole-dataset health audit (ignores sidebar filters): raw vs eligible scorecards, **Order Cleaning Funnel**, ingestion warnings, bad dates, invalid values, excluded orders, and missing stage timestamps |
| **AI Report** | One-click **3-bullet executive brief** (optional Gemini API with totals-only payload, 5-call/session cap, digit check, and rule-based fallback) plus **one-click Download Executive Report (`.md`)** |

---

## How to Use It (Setup + 60-Second Tour)

### 1. Run Locally
1. **Create & activate a virtual environment** (Python `3.12` or `3.13`):
   - Windows (PowerShell):
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```
   - macOS / Linux:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Launch the Control Tower** (works immediately using the included `data/processed/delivery.db`):
   ```bash
   streamlit run app/streamlit_app.py
   ```
4. **Open in your browser:** `http://localhost:8501`

### 2. Optional Actions
- **Run all 178 tests:** `python -m pytest`
- **Rebuild the database from raw CSVs:** place the 7 Olist CSV files in `data/raw/` and run `python -m src.build_db`
- **Enable live Gemini AI briefs:** copy `.env.example` to `.env` and add `GEMINI_API_KEY` and `GEMINI_MODEL` from Google AI Studio (leave blank to use the built-in rule-based summary)
- **Explore in Jupyter:** open [notebooks/01_exploration.ipynb](notebooks/01_exploration.ipynb)

### 3. 60-Second Interactive Tour
1. On **Control Tower**, keep **Orders** selected and click **Inspect** on the top delayed order (`#1b3190b2...`, **188d late**). Watch the map lock onto `SP → RJ`, the timeline draw `205.2d` of carrier transit vs `20.0d` promised, and the right drawer display `R$144.99` and `2 / 5` stars.
2. Hover the top-right corner of the map for **Zoom `+`/`−`**, **Pan**, and **Reset** (or **double-click** anywhere on the map to reset smoothly).
3. Switch **Choropleth**, toggle **Customer / Seller**, or click **Routes / Regions / Sellers** to compare systemic patterns against individual outliers.
4. Open the **top-left sidebar toggle (`»`)** to filter by date range, states, category, delay bucket, or minimum order threshold — filters persist across all 6 pages!
5. Jump to **AI Report** → click **Write 3-bullet summary** → **Download Executive Report (`.md`)**.

---

## Tech Stack & Why Each Tool Was Chosen

| Layer | Technology | Why Chosen |
|---|---|---|
| **Language** | Python `3.12` / `3.13` | Clean ecosystem for ETL, SQLite automation, testing, and web delivery |
| **Data Processing** | `pandas 3.0`, `NumPy 2.5` | Reliable CSV parsing, vectorized cleaning, date math, and summary calculations |
| **Database & SQL** | `SQLite` (read-only mode) | Zero-setup portable DB (`34.9 MB`), fast indexed joins, CTEs, `ROW_NUMBER()`, parameterized queries |
| **Visualization** | `Plotly 7.3` + local GeoJSON (`179 KB`) | Interactive zoomable geo maps, timelines, donuts, heatmaps, and combos — 100% offline capable |
| **Web App & UI** | `Streamlit 1.69` + custom CSS/SVG | Rapid Python delivery elevated with `Inter` + `JetBrains Mono`, matte dark theme, and responsive layout |
| **Optional AI** | `google-genai 3.12`, `python-dotenv` | Aggregate-only executive briefs with strict digit verification and deterministic fallback |
| **Testing & CI** | `pytest 9.1` + `AppTest` + GitHub Actions | 178 automated checks covering SQL, ETL, UI pages, AI guardrails, and worst/edge/best cases |

---

## Project Structure

```text
├── app/
│   ├── streamlit_app.py        # Entry point, caching, error boundary, page registry
│   ├── assets/                 # Simplified offline regional GeoJSON (179 KB)
│   ├── components/
│   │   ├── theme.py            # Matte dark CSS, typography, SVG icons, shared shell
│   │   ├── charts.py           # Map, sparkline, 4-stage timeline, donut, tables
│   │   ├── filters.py          # Persistent sidebar filters & Reset control
│   │   └── kpi_cards.py        # Semantic KPI card grids
│   └── views/
│       ├── overview.py         # 4-zone interactive Control Tower cockpit
│       ├── where_it_fails.py   # Regional map, categories, route heatmap, top sellers
│       ├── time_trends.py      # Monthly combo, weekday risk, stages, promise curve
│       ├── customer_impact.py  # Reviews, 1–5★ distribution, repeat-buyer rate
│       ├── data_quality.py     # Cleaning funnel & full dataset audit tables
│       └── ai_report.py        # Guarded Gemini brief & Executive Report (.md)
├── data/
│   ├── raw/                    # Raw CSV files (git-ignored)
│   └── processed/              # Built delivery.db (34.9 MB, schema v2)
├── notebooks/
│   └── 01_exploration.ipynb    # Reproducible exploratory walkthrough
├── reports/
│   └── findings.md             # Full verified findings & recommendations
├── sql/
│   ├── 01_schema.sql           # meta, quality, order_facts, order_links
│   ├── 02_order_facts.sql      # Fact table & anti-double-counting transforms
│   └── 03..06_*.sql            # KPIs, buffers, rankings, trends, reviews, repeats
├── src/
│   ├── config.py               # Central paths, schemas, thresholds & labels
│   ├── load_data.py            # Strict CSV loader with clear error messages
│   ├── validate.py             # Cleaning, deduplication & exclusion auditing
│   ├── build_db.py             # Atomic .tmp build + parity & integrity checks
│   ├── queries.py              # Read-only DB layer & parameterized cockpit_data()
│   ├── metrics.py              # Formatting, bottleneck, funnel, CSV safety, MD report
│   ├── ai_summary.py           # Totals-only Gemini client + digit check + fallback
│   └── logging_setup.py        # Rotating logs (no keys, IDs, or raw rows)
├── tests/                      # 178 tests (baseline + edge cases + Control Tower)
├── .github/workflows/tests.yml # Automated CI on push & pull requests
├── .streamlit/config.toml      # Dark theme, minimal toolbar, telemetry off
├── LICENSE                     # MIT (code) + data attribution note
└── requirements.txt
```

---

## Security, Reliability & Honest Limitations

| Area | How It Is Handled |
|---|---|
| **SQL Injection** | Every dynamic value uses `?` placeholders; sort clauses use strict allowlists; `LIKE` wildcards (`%`, `_`, `\`) are escaped |
| **XSS Safety** | Every dynamic string rendered inside custom HTML cards/banners/tooltips passes through `html.escape()` |
| **CSV Formula Injection** | Downloadable cells starting with `=`, `+`, `-`, or `@` are prefixed with `'` |
| **AI Privacy & Hallucinations** | Only aggregate totals leave the app (zero IDs/rows); every digit in the reply must match sent numbers; capped at 5 calls/session; errors fall back cleanly |
| **Edge-Case Resilience** | Verified across `0` orders, `1` order, `100%` on-time, `100%` late, negative promised windows, `>365d` delays, missing/corrupt GeoJSON, `NULL` customer IDs, and duplicate seller prefixes |
| **Data Limitations** | Sample data is a historical snapshot (`2016–2018`) from one marketplace, not a live courier feed. Map nodes represent regional centroids (no street addresses stored). Correlations do not prove causation. AI digit-checking does not inspect numbers written as words |

---

## Key Definitions

- **Eligible order:** status `delivered`, non-null purchase/delivery/promised dates, delivered on or after purchase.
- **Days late:** delivery calendar date minus promised calendar date (`> 0` = late).
- **On-time %:** on-time eligible orders ÷ total eligible orders.
- **Average / median delay:** calculated across late orders only.
- **Order value affected:** item price of late orders (freight reported separately). It is **not** revenue lost.
- **Worst:** highest late %, ties broken by higher order count (`≥ 30` orders per group by default).
- **Incomplete month:** fewer than 100 orders, or the first / last month in the full dataset.

---

## Deploy to Streamlit Community Cloud

1. Push the repository (includes `data/processed/delivery.db` at `34.9 MB`; excludes `data/raw/`, `.env`, `.venv/`, and `logs/`).
2. In Streamlit Community Cloud, create an app pointing to main file `app/streamlit_app.py`.
3. *(Optional)* Add `GEMINI_API_KEY` and `GEMINI_MODEL` in **Secrets** *(note: public visitors share your API quota despite the 5-call/session limit — leave blank to safely serve rule-based briefs).*

---

## 10 Interview Questions You Can Answer

1. **What counts as late?** Delivered on a calendar day after the promised date.
2. **Why compare dates instead of timestamps?** Promised dates are stored at midnight, so same-day deliveries would falsely appear late.
3. **How did you prevent double counting?** Aggregated items and picked the latest review per order *before* joining onto `order_facts`, plus `DISTINCT` on `order_links`.
4. **Why `LEFT JOIN` instead of `INNER JOIN`?** Orders missing items or reviews must still count in delivery performance.
5. **Why show both average and median delay?** Extreme delays (like `188` days) pull the mean sharply above a typical late order (`7.0` days).
6. **How do you use `ROW_NUMBER()`?** Ranks reviews per order (latest first) and orders per customer (`customer_unique_id` first order for repeat-buyer tracking).
7. **Why enforce a minimum order count (`30`)?** One late order out of one is `100%`, which severely distorts operational rankings.
8. **Does lateness cause bad reviews and fewer repeat orders?** The data shows strong associations (`−2.02★`, `−0.6 pp` repeat rate); proving causation needs controlled experiments.
9. **How do you harden a Streamlit + SQLite + LLM app?** Parameterized `?` queries, `html.escape()` XSS protection, CSV formula escaping, read-only DB connections, atomic `.tmp` builds, and totals-only LLM prompts with digit verification.
10. **How would you extend this multi-country?** Swap or register regional GeoJSON boundaries and CSV ingestion adapters in `src/config.py` — the cockpit UI, SQL fact model, and tests stay unchanged.

---

## License & Data Attribution

- **Project Code:** Licensed under the [MIT License](LICENSE).
- **Sample Database:** Derived from the [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), licensed under **CC BY-NC-SA 4.0** (non-commercial use only). That license remains separate from the MIT license covering the project code.
