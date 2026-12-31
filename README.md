# 🚚 E-commerce Late Delivery Control Tower

![Tests](https://github.com/tanya-rajput/ecommerce-late-delivery-analyzer/actions/workflows/tests.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12%20%7C%203.13-0072B2?logo=python&logoColor=white)
![SQLite](https://img.shields.io/badge/Database-SQLite-0F172A?logo=sqlite&logoColor=white)
![Streamlit](https://img.shields.io/badge/UI-Streamlit-D55E00?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Charts-Plotly-0F9D8A?logo=plotly&logoColor=white)
![License](https://img.shields.io/badge/Code%20License-MIT-blue)

**Core Question:** How often do orders arrive late, where do delays build up, how do they relate to customer experience, and what should operations fix first?

An end-to-end **SQL + Python + Plotly + Streamlit** analytics control tower designed to ingest messy multi-table e-commerce order logs, validate and model them cleanly in SQLite, pinpoint bottlenecks across regions/routes/stages, and generate **guarded executive summaries** with optional Gemini AI integration.

> **Current sample dataset:** [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (CC BY-NC-SA 4.0, non-commercial use only). The pipeline architecture is modular and ready to extend to additional countries and marketplaces.

---

## 📊 Key Results (Sample Run — 96,470 Eligible Orders)

| Measure | Value |
|---|---|
| Eligible orders (`2016-09-15` to `2018-08-29`) | **96,470** (from 99,441 raw orders) |
| On-time / Late | **93.2%** on time · **6.8%** late (**6,534** orders) |
| Avg / Median delay (late orders) | **10.6 days** / **7.0 days** |
| Order value affected (items) | **R\$985,924.34** *(freight: R\$164,967.79 · not money lost)* |
| Biggest delivery-stage gap | **Carrier transit: +19.9 days** (`27.9d` late vs `8.0d` on time) |
| Promised vs Actual delivery | On-time: `24.5d` promised / `10.9d` actual · Late: `23.3d` promised / `33.9d` actual |
| Average review score | **4.29 / 5** (on time) vs **2.27 / 5** (late) — **−2.02★ gap** |
| Repeat purchases (1st order outcome) | **3.0%** after on-time vs **2.4%** after late |
| Worst seller / customer state | **MA** (`19.0%` late, 389 orders) / **AL** (`21.4%` late, 397 orders) |
| Worst route (≥ 30 orders) | **PR → AL** (`30.6%` late, 36 orders) |

See full analysis and recommendations in [reports/findings.md](reports/findings.md).

---

## 🏗️ Architecture

```mermaid
flowchart LR
    A["7 Raw CSV Files"] --> B["load_data.py<br/>Schema & Encoding Checks"]
    B --> C["validate.py<br/>Clean, Dedupe & Audit"]
    C --> D["build_db.py<br/>Atomic Build (.tmp → replace)"]
    D --> E["SQLite (delivery.db)<br/>order_facts + order_links"]
    E --> F["Parameterized SQL Queries<br/>03_kpis · 04_rankings · 05_trends · 06_reviews"]
    F --> G["6-Page Control Tower<br/>Streamlit + Plotly + Local GeoJSON"]
    F --> H["Optional Gemini AI Brief<br/>Totals Only + Number Guardrail"]
```

---

## 📱 Dashboard Pages

| Page | What It Shows |
|---|---|
| **Overview** | KPI signal cards, on-time vs late donut gauge, delay buckets, 3-step delivery pipeline highlighting the bottleneck, promised-vs-actual strip, and 3 action cards |
| **Where It Fails** | Tabbed view with an **offline interactive regional map** (Customer / Seller toggle), category rankings, route heatmap (`late %`, `orders`, `late orders` on hover), top 25 sellers, and inline progress bars |
| **Time Trends** | Monthly late-% & volume combo chart (incomplete months marked `✕`, overall average line), weekday pattern, stage duration comparison, and promised-window risk curve |
| **Customer Impact** | Review score comparison, 1★–5★ stacked rating distribution, delay-bucket scores, and repeat-purchase rate by first-order delivery outcome (`customer_unique_id`) |
| **Data Quality** | Whole-dataset audit: health scorecards, **Order Cleaning Funnel** (`99,441 → 96,470`), exclusions, bad dates, invalid values, and missing stage timestamps |
| **AI Report** | Optional Gemini 3-bullet manager brief (totals only, 5-call session cap, strict digit check, rule-based fallback) + **one-click Executive Report (`.md`) download** |

---

## 🛠️ Tech Stack

- **Language:** Python `3.12` / `3.13`
- **Data & Math:** `pandas`, `NumPy`
- **Database:** `SQLite` (read-only connections, CTEs, `ROW_NUMBER()`, `DISTINCT`, `?` parameterized queries)
- **Visualization & UI:** `Streamlit`, `Plotly`, local simplified GeoJSON choropleth (`179 KB`, works offline)
- **AI (Optional):** Google Gemini API (`google-genai`) with `python-dotenv`
- **Testing & CI:** `pytest` (73 tests incl. Streamlit `AppTest` + worst/edge/best cases) & GitHub Actions

---

## 📂 Project Structure

```text
├── app/
│   ├── streamlit_app.py        # Entry point, caching, navigation, error boundary
│   ├── assets/                 # Simplified local regional GeoJSON (offline map)
│   ├── components/             # Control Tower CSS theme, KPI cards, charts, filters
│   └── views/                  # 6 dashboard pages
├── data/
│   ├── raw/                    # Raw CSVs (git-ignored)
│   └── processed/              # Built delivery.db (34.9 MB, schema v2)
├── notebooks/
│   └── 01_exploration.ipynb    # Exploratory walkthrough
├── reports/
│   └── findings.md             # Real findings & business recommendations
├── sql/
│   ├── 01_schema.sql           # Tables: meta, quality, order_facts, order_links
│   ├── 02_order_facts.sql      # Fact table & anti-double-counting joins
│   └── 03..06_*.sql            # KPIs, buffers, rankings, trends, reviews, repeats
├── src/
│   ├── config.py               # Central paths, columns, rules & thresholds
│   ├── load_data.py            # CSV loader with encoding & schema validation
│   ├── validate.py             # Cleaning, deduplication & exclusion auditing
│   ├── build_db.py             # Atomic .tmp build + Python/SQL parity check
│   ├── queries.py              # Read-only DB access & parameterized filtering
│   ├── metrics.py              # Formatting, funnel, bottleneck, CSV safety, MD report
│   ├── ai_summary.py           # Optional Gemini brief + digit check + fallback
│   └── logging_setup.py        # Rotating logs (no secrets, IDs, or rows)
├── tests/                      # 73 unit, SQL, AI-guardrail, UI & edge-case tests
├── .github/workflows/tests.yml # CI running pytest on every push
└── requirements.txt
```

---

## ⚡ Quick Setup & Run

1. **Create & activate a virtual environment** (Python 3.12 or 3.13):
   - Windows: `python -m venv .venv` then `.venv\Scripts\Activate.ps1`
   - Mac/Linux: `python3 -m venv .venv` then `source .venv/bin/activate`
2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```
3. **Run the dashboard immediately** (uses the pre-built `data/processed/delivery.db`):
   ```bash
   streamlit run app/streamlit_app.py
   ```
4. **Rebuild the database from raw CSVs (optional):**
   Place the 7 Olist CSV files in `data/raw/` and run:
   ```bash
   python -m src.build_db
   ```
5. **Run the test suite:**
   ```bash
   python -m pytest
   ```
6. **Enable optional AI briefs:** copy `.env.example` to `.env` and add `GEMINI_API_KEY` and `GEMINI_MODEL` from Google AI Studio. Without a key, the app uses a built-in rule-based summary.

---

## 📐 Key Definitions

- **Eligible order:** status `delivered`, non-null purchase/delivery/promised dates, delivered on or after purchase.
- **Days late:** delivery calendar date minus promised calendar date. Late if `> 0`.
- **On-time %:** on-time eligible orders ÷ all eligible orders.
- **Average / median delay:** late orders only.
- **Order value affected:** item price on late orders (freight reported separately). Not money lost.
- **Worst:** highest late %, ties broken by more orders (`≥ 30` orders per group by default).
- **Incomplete month:** fewer than 100 orders, or the first / last month of the dataset.

---

## 🔒 Security, Reliability & Limitations

- **SQL injection safe:** all dynamic filter values use `?` parameters.
- **CSV formula injection safe:** exported cells starting with `=`, `+`, `-`, or `@` are prefixed with `'`.
- **XSS safe:** dynamic values rendered into HTML cards are escaped with `html.escape()`.
- **AI guardrails:** only aggregate totals are sent (no IDs or customer rows); every digit in the reply is checked against sent data; session capped at 5 calls; failures fall back cleanly.
- **Limitations:** Sample data covers 2016–2018 from one marketplace; no warehouse/carrier-name data; correlations do not prove causation; digit-check does not catch numbers written as words.

---

## 🌐 Deploy to Streamlit Community Cloud

1. Push this repo (includes `data/processed/delivery.db` at `34.9 MB`; excludes `data/raw/` and `.env`).
2. Create an app on Streamlit Community Cloud with main file `app/streamlit_app.py`.
3. *(Optional)* Add `GEMINI_API_KEY` and `GEMINI_MODEL` in **Secrets** *(note: public visitors share your quota despite the 5-call/session limit — leave blank to serve safe rule-based briefs).*

_Live demo link & screenshots: add after deployment._

---

## 🎯 10 Interview Questions You Can Answer

1. **What counts as late?** Delivered on a calendar day after the promised date.
2. **Why compare dates and not timestamps?** Promised dates are stored at midnight, so same-day delivery would falsely look late.
3. **How did you avoid double counting?** Aggregated items and selected the latest review per order *before* joining onto `order_facts`.
4. **Why `LEFT JOIN`?** Orders missing items or reviews must still count in delivery performance.
5. **Why show the median delay too?** A few extreme delays pull the mean sharply upward.
6. **What does `ROW_NUMBER()` do?** Ranks reviews per order (latest first) and orders per customer (first order for repeat-rate tracking).
7. **Why require a minimum order count?** 1 late order out of 1 equals 100% late, which misleads decision-makers.
8. **Does lateness cause bad reviews or churn?** The data shows strong correlation; proving causation requires controlled analysis.
9. **How do you prevent SQL & CSV injection?** Parameterized `?` queries and formula-character escaping on CSV downloads.
10. **What would you add next with richer data?** Multi-country adapters, carrier/warehouse IDs, shipping mode, and SLA cost estimates.

---

## 📄 License

- **Code:** Licensed under the [MIT License](LICENSE).
- **Sample Data:** Olist Brazilian E-Commerce dataset is licensed under CC BY-NC-SA 4.0 (non-commercial use only).
