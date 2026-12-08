# Aviation Ticket Market Analysis & Regulatory Supervision

End-to-end data analysis, violation detection, interactive regulatory dashboard, lead-time pricing study, and unsupervised machine learning anomaly detection on online airline ticket supply data (`22,722` records across `641` routes, `45` airlines, and `5` ticket-selling portals).

📄 **Full Analytical Report (Parts 1–5):** [`docs/analysis_report.md`](docs/analysis_report.md)

---

## Key Project Highlights

| Project Section | Core Method & Tooling | Key Verified Output |
| :--- | :--- | :--- |
| **Data Structuring & Translation** | Non-destructive pipeline (`src/02_clean_and_structure.py`) | `22,722` rows preserved (`0` dropped); `7,329` Persian `aircraft` records translated cleanly to English; full change log generated. |
| **Part 1 — Data & Analytical Capacity** | Schema audit & regulatory gap analysis | `6` proposed regulatory analyses, `7` data quality findings (e.g., `882` negative lead-time rows, `14.52%` missing/`DEF` aircraft), and `5` structural limitations. |
| **Part 2 — Violation Detection** | Literature review + two-tier rule engine (`src/03_violation_detection.py`) | Assessed `5` common Iranian aviation violations; flagged **`222` (`0.98%`)** suspected overpricing & same-flight cross-agency markup cases (`al` `14.29%` vs. `se` `3.92%`). |
| **Part 3 — Interactive Dashboard** | Single-page `Streamlit` + `Plotly` app (`dashboard/app.py`) | `5` KPIs, `6` interactive charts, and `5` filters (`Flight Date`, `Route`, `Airline`, `Agancy`, `Cabin`). |
| **Part 4 — Price Trend Analysis** | Route-normalized index & multi-snapshot tracking (`src/04_price_trend_analysis.py`) | Quantified last-minute market polarization (`P90` up to `1.53×`, `P25` `<0.80×`), `5,351` multi-snapshot flights, and `MHD-THR`, `SYZ-THR`, `IST-IKA` curves (`5` figures). |
| **Part 5 — ML Anomaly Detection** | `IsolationForest` (`300` trees) + `StandardScaler` on `6` contextual features (`src/05_anomaly_detection.py`) | Flagged **`228` (`1.00%`)** multidimensional anomalies (`91.2%` in `>=10`-offer segments); uncovered `189` new anomalies beyond Part 2 rules (`4` figures). |

---

## Visual Highlights

### Market-Wide Lead-Time Polarization (Part 4)
![Market-Wide Lead-Time Price Curves](outputs/figures/part4_fig1_market_lead_time_raw_vs_normalized.png)

### Route-by-Route Normalized Price Index Heatmap (Part 4)
![Normalized Price Index Heatmap](outputs/figures/part4_fig4_heatmap_route_leadtime.png)

### ML Feature Separation & Rule Cross-Validation (Part 5)
![Feature Separation and Overlap](outputs/figures/part5_fig4_feature_drivers_and_overlap.png)

---

## Repository Structure

```text
flight-ticket-market-analysis/
├── data/
│   ├── raw/
│   │   └── Data(5).xlsx                           # Original Excel source (untouched)
│   └── processed/
│       └── tickets_cleaned.csv                    # Structured & English-translated dataset
├── src/
│   ├── 01_inspect_data.py                         # Initial schema & Persian-text audit
│   ├── 02_clean_and_structure.py                  # Non-destructive cleaning & translation
│   ├── 03_violation_detection.py                  # Part 2: Cross-agency & peer overpricing checks
│   ├── 04_price_trend_analysis.py                 # Part 4: Market & 3-route lead-time analysis
│   └── 05_anomaly_detection.py                    # Part 5: Isolation Forest anomaly detection
├── dashboard/
│   └── app.py                                     # Part 3: Interactive Streamlit + Plotly dashboard
├── outputs/
│   ├── figures/                                   # 9 high-resolution (300 DPI) PNG charts
│   └── tables/                                    # Audit logs, summary tables & flagged CSVs
├── docs/
│   └── analysis_report.md                         # Complete report covering Parts 1 through 5
├── .gitignore
├── requirements.txt
└── README.md
```

---

## How to Reproduce & Run Locally

### 1. Clone the Repository and Set Up Virtual Environment
```bash
git clone https://github.com/sinusff/flight-ticket-market-analysis.git
cd flight-ticket-market-analysis
python -m venv .venv
```

Activate the virtual environment:
* **Windows (`PowerShell`):**
  ```powershell
  .\.venv\Scripts\Activate.ps1
  ```
* **macOS / Linux:**
  ```bash
  source .venv/bin/activate
  ```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Re-Run the Analytical Pipeline (Optional — Pre-Computed Outputs Included)
Run scripts sequentially from the project root:
```bash
python src/01_inspect_data.py
python src/02_clean_and_structure.py
python src/03_violation_detection.py
python src/04_price_trend_analysis.py
python src/05_anomaly_detection.py
```

### 4. Launch the Interactive Regulatory Dashboard
```bash
streamlit run dashboard/app.py
```
The dashboard will open in your browser (typically at `http://localhost:8501`).