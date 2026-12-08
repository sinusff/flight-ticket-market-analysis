# Aviation Ticket Market Analysis & Regulatory Supervision Report

---

## Part 1: Data Understanding, Analytical Proposals, and Data Quality & Limitations

### 1.1 Dataset Overview
The dataset (`Data(5).xlsx`, sheet `Tickets`) contains **22,722 records** and **13 original columns** representing online airline ticket supply offers collected across multiple crawl timestamps (`2026-11-02` to `2026-11-18`) for flights scheduled between `2026-11-02` and `2026-11-25`.
- **Unique records (`id`):** `22,722` (0 exact duplicate rows).
- **Routes (`origin-dest`):** `641` unique routes covering both domestic Iranian airports (e.g., `THR`, `MHD`, `SYZ`, `AWZ`, `KIH`, `TBZ`, `IFN`) and international hubs (e.g., `IST`, `DXB`, `NJF`, `IKA`).
- **Market participants:** `45` distinct `Airline_Code` values and `5` ticket-selling websites (`Agancy`: `se`, `fl`, `al`, `sn`, `ti`).
- **Cabin classes (`cabin`):** Standardized into `Economy` (`18,743` rows), `Business` (`3,940` rows), and `PremiumEconomy` (`39` rows).

---

### 1.2 Proposed Practical Analyses for a Regulatory Body

#### Analysis 1: Cross-Agency Price Dispersion & Markup Monitoring
- **Objective & Business Question:** For the exact same flight, cabin class, and crawl window, how widely do ticket prices vary across different online travel agencies (`Agancy`)? Are specific platforms systematically adding higher markups or displaying inconsistent fares?
- **Proposed Method:** Group records by `(flight_date, flight_Num, origin, dest, cabin, Airline_Code)` within tight `crawled_at` windows (e.g., same hour); compute the price spread (`max - min`), percentage deviation from the cross-agency median/minimum, and an agency-level markup index.
- **Expected Output & Regulatory Value:** An agency markup scorecard and price-spread distribution charts. Helps regulators detect hidden service fees, unauthorized markups, and lack of price transparency across sales platforms.

#### Analysis 2: Dynamic Pricing & Last-Minute Price Surge Analysis
- **Objective & Business Question:** How do ticket prices change as departure approaches (`hours_to_flight` decreasing), and which routes or airlines exhibit sharp last-minute price surges?
- **Proposed Method:** Bucket offers by `days_to_flight` / `hours_to_flight` intervals and calculate normalized price indices (ratio of offered `price` to the route-cabin baseline median) across quantile curves (`Median`, `P75`, `P90`) at both market and route levels.
- **Expected Output & Regulatory Value:** Lead-time pricing curves segmented by route and airline. Enables supervisory bodies to identify routes experiencing severe last-minute price spikes and assess where capacity expansion or fare-cap monitoring is most urgent.

#### Analysis 3: Route Market Concentration (`HHI`) vs. Price Levels
- **Objective & Business Question:** Which routes suffer from monopoly or oligopoly airline concentration, and does lower competition correlate with higher ticket prices and volatility?
- **Proposed Method:** Deduplicate distinct scheduled flights `(flight_date, flight_Num, origin, dest, Airline_Code)` per route, compute each airline's supply share and the Herfindahl-Hirschman Index (`HHI`), and analyze the relationship between route `HHI` and median/dispersion of `price`.
- **Expected Output & Regulatory Value:** Route concentration rankings and an `HHI` vs. price scatter plot flagging high-concentration routes. Supports aviation authorities in route licensing, slot allocation, and anti-monopoly oversight.

#### Analysis 4: Statistical & Machine Learning Price Anomaly Detection
- **Objective & Business Question:** Which listed ticket offers show statistically abnormal pricing behavior (extreme high spikes, suspiciously low bait fares, or anomalous agency/airline combinations) compared to peer flights?
- **Proposed Method:** Engineer contextual features (route-cabin median price, modified Z-score via `MAD`, `hours_to_flight`, airline/agency indicators) and apply an unsupervised anomaly detection method (e.g., `Isolation Forest` or robust statistical thresholding) to score suspicious offers.
- **Expected Output & Regulatory Value:** A prioritized audit queue of flagged offers with anomaly scores and interpretable drivers. Enables regulators to replace manual spot-checks with targeted, data-driven enforcement audits.

#### Analysis 5: Offer Persistence & Intraday Repricing Volatility
- **Objective & Business Question:** How stable are ticket prices for a single flight across consecutive `crawled_at` snapshots, and are certain flights experiencing abnormal rapid repricing or intermittent disappearance/reappearance?
- **Proposed Method:** Track individual flight identities `(flight_date, flight_Num, origin, dest, cabin, Airline_Code, Agancy)` longitudinally across sorted `crawled_at` timestamps to measure price-change frequency, jump magnitude (`%` change), and listing continuity.
- **Expected Output & Regulatory Value:** Flight volatility profiles and sudden-jump alerts. Helps uncover aggressive algorithmic repricing, speculative seat holding, or unstable inventory display practices.

#### Analysis 6: Cabin-Class Multiplier & Aircraft Metadata Compliance Audit
- **Objective & Business Question:** How consistent is the price premium between `Business` and `Economy` across airlines and routes, and where are missing or placeholder aircraft descriptions (`DEF` / `NaN`) concentrated?
- **Proposed Method:** Compute `Business / Economy` price ratios on matching `(flight_date, flight_Num, route, Airline_Code)` pairs and cross-tabulate missing/`DEF` aircraft rates across `Agancy` and `Airline_Code`.
- **Expected Output & Regulatory Value:** Cabin-markup benchmarks and an OTA metadata compliance report. Assists regulators in detecting disguised fare hikes (e.g., mislabeling economy capacity as higher-tier cabins) and enforcing accurate flight information disclosure.

---

### 1.3 Key Data Quality Issues Identified

1. **Mixed-Language & Non-Standardized `aircraft` Strings (`14.52%` unusable + `7,329` Persian rows):**
   - `2,678` rows (`11.79%`) are `NaN`, and `622` rows (`2.74%`) contain the placeholder string `'DEF'`.
   - `7,329` rows (`32.25%`) were recorded in Persian/Arabic across `26` variants—including diacritic/character inconsistencies (e.g., `بوئينگ 737` vs. `بويينگ 737`, `اِمبرائر` vs. `امبرائر`)—alongside mixed English casing (`Boeing 737` vs. `BOEING 737`), resulting in `189` unique English values even after translating Persian entries.
2. **Negative Lead Times (`crawled_at > dep_datetime`):**
   - `882` rows (`3.88%`) have a crawl timestamp *after* the scheduled departure timestamp (`hours_to_flight < 0`). This likely reflects either a timezone mismatch between `crawled_at` and local `dep_time`, delayed flights remaining listed, or crawler clock drift.
3. **Inconsistent Capitalization in `cabin`:**
   - `24` rows used uppercase or lowercase variants (`ECONOMY`, `economy`, `business`, `BUSINESS`) instead of standard `Economy` and `Business`.
4. **Missing & Wide-Ranging `flight_Num`:**
   - `92` rows (`0.40%`) lack `flight_Num` (forcing raw integer codes to load as `float64`), and values span from `1` to `322,112`, indicating mixed numbering conventions (e.g., standard vs. charter/agency-specific codes).
5. **Extreme Right-Skew & Unspecified Currency in `price`:**
   - `price` spans from `20,000,000` to `14,087,550,000` (median: `140,500,000`), with no explicit currency column (values align with Iranian Rials). Extreme upper-tail values may reflect international multi-leg business fares, data entry errors, or genuine pricing anomalies.
6. **Severe Agency (`Agancy`) Coverage Imbalance & Column Typo:**
   - `se` (`53.33%`), `fl` (`31.04%`), and `al` (`15.54%`) make up `99.92%` of the dataset, whereas `sn` (`13` rows / `0.06%`) and `ti` (`6` rows / `0.03%`) have minimal sample sizes. Additionally, the source column name `Agancy` contains a spelling typo.
7. **Future / Shifted Dates & Arrival-Date Ambiguity:**
   - `flight_date` and `crawled_at` carry `2026-11` dates (likely shifted/anonymized timestamps). Moreover, `arr_time` only records clock time without an arrival date, creating ambiguity for overnight flights crossing midnight.

---

### 1.4 Dataset Limitations for Regulatory Analysis

1. **Supply-Only Visibility (No Sales Volume or Remaining Seats):** The dataset captures offered ticket prices at crawl moments, not actual transaction volumes, load factors, or remaining seat counts (`capacity`). High prices right before departure could reflect last-seat scarcity rather than misconduct.
2. **Missing Fare Rules & Flight Type (Charter vs. Scheduled):** There are no indicators for charter vs. scheduled flights, refundability, baggage allowance, or fare buckets—meaning two different prices on the same flight could legitimately represent different ticket conditions.
3. **Anonymized Entity Identifiers (`Airline_Code`, `Agancy`):** Because airline and agency identifiers are masked codes (`1`–`45`, `se`, `fl`, etc.), findings cannot be directly mapped to real-world operators or matched to airline-specific regulatory records without an external mapping key.
4. **Absence of Official Price Ceilings / Reference Tariffs:** Without official regulatory fare caps per route and cabin class, overpricing can only be evaluated *relatively* (against market peers) rather than *legally* against official approved tariffs.
5. **Short Temporal Window (~16 Days of Crawls):** Crawls span only `2026-11-02` to `2026-11-18`, limiting analysis of seasonal peaks (e.g., Nowruz, religious holidays, or multi-month inflation trends).
---

## Part 2: Understanding & Identifying Aviation Ticket Violations

### 2.1 Common Violations in Iran's Aviation Ticket Market & Detection Feasibility

Based on regulatory oversight frameworks in Iran's civil aviation sector, five widespread violations occur in online airline ticket supply and distribution:

| # | Common Violation | Description | Detectable with Existing Data? | Feasibility Justification |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Overpricing Above Approved Fare Caps** (*Geran-foroushi*) | Selling domestic tickets above official ceiling tariffs set for each route and cabin class. | **Partially** *(Relative Peer Outliers Only)* | Official government fare-cap lookup tables per route/airline are missing, so legal cap breaches cannot be proven directly; however, extreme upper-tail outliers relative to route-cabin peers can be flagged. |
| **2** | **Unauthorized Cross-Agency Markups & Hidden Surcharges** | Online travel agencies (OTAs) adding hidden service fees or inflated markups on identical flights offered simultaneously at lower prices elsewhere. | **Yes** *(Suspicious Cases Strongly Detectable)* | Comparing prices across different `Agancy` portals for the exact same `(flight_date, dep_time_str, flight_Num, origin, dest, cabin, Airline_Code)` within tight `crawled_at` windows directly exposes platform-level price markups. |
| **3** | **Fake Chartering & Forced Bundling / Fare-Class Manipulation** | Labeling scheduled capacity as charter seats or bundling mandatory services (hotels/tours) and higher fare buckets to bypass economy caps. | **No** | The dataset lacks fields distinguishing scheduled vs. charter tickets, fare basis codes, refundability rules, or package bundling. |
| **4** | **Artificial Seat Hoarding & Gradual Withholding** (*Ehtekar-e Sandali*) | Deliberately withholding seats early and releasing limited inventory near departure at inflated last-minute prices. | **No** *(Only Weak Indirect Proxies)* | Proving seat hoarding requires aircraft `capacity`, `remaining_seats`, and booking load-factor data, none of which exist in this crawl snapshot dataset. |
| **5** | **Unlicensed Portal Sales & Bait-and-Switch / Phantom Pricing** | Unapproved websites reselling scraped tickets or advertising artificially low "bait" prices that jump or vanish upon checkout. | **Partially** *(Behavioral Signals Only)* | Because `Agancy` codes (`se`, `fl`, `al`, `sn`, `ti`) are anonymized, portals cannot be cross-checked against `CAO.IRI`'s official whitelist of licensed sellers, though erratic jumps or extreme low outliers can be monitored. |

#### Cited Regulatory Sources & Frameworks
1. **Civil Aviation Organization of Iran (`CAO.IRI` — `cao.ir`):** Domestic passenger fare directives, oversight circulars for online ticket distribution portals, and licensing lists for authorized aviation sales websites.
2. **Ministry of Roads and Urban Development (`MRUD` — `mrud.ir`):** Regulatory supervision announcements on airfare ceiling enforcement and seasonal capacity/pricing inspections.
3. **Iran Consumer Rights Protection Law & Enforcement Bodies:** Joint oversight rules enforced by the **Consumer and Producer Protection Organization** (*Sazman-e Hemayat*) and **Governmental Discretionary Punishments Organization** (*Ta'zirat-e Hokoomati*) regarding price transparency, prohibition of unauthorized surcharges, and overpricing penalties.
4. **Association of Iranian Airlines:** Industry rate-sheet frameworks defining baseline domestic cabin tariffs across routes.

---

### 2.2 Selected Violation & Detection Methodology (`src/03_violation_detection.py`)

We selected **Suspected Overpricing & Unauthorized Cross-Agency Markup** and implemented a two-tier, non-destructive rule engine on `tickets_cleaned.csv` (`22,722` records):

#### Check A — Cross-Agency Same-Flight Markup (Platform Level)
* **Matching Key:** Records with valid `flight_Num` are grouped by exact `(flight_date, dep_time_str, flight_Num, origin, dest, cabin, Airline_Code)`—including `dep_time_str` prevents comparing distinct departures that share a `flight_Num` (our diagnostic flagged `945` multi-departure-time groups when `dep_time_str` was omitted).
* **Peer Comparison Rule:** Each offer is compared **strictly against competing agencies** (`Agancy != current Agancy`) crawled within a **`±60-minute`** `crawled_at` window (with sensitivity verified at `±30 min` and `±120 min`).
* **Flagging Condition:** Triggered when `price` exceeds the lowest simultaneous competing-agency offer by **`>= 20%`** AND at least **`10,000,000`** (monetary units), filtering out trivial rounding differences.

#### Check B — Route-Cabin Extreme Peer Overpricing (Market Level)
* **Segment Baseline:** Offers are evaluated within `(route, cabin)` segments containing `>= 15` listings.
* **Flagging Condition:** Triggered when `price >= 2.0 × segment_median` **AND** `price > Q3 + 3.0 × IQR` (Tukey extreme upper fence).
* **Lead-Time Confirmation:** To avoid misclassifying normal last-minute price increases as overpricing, each Check B flag is cross-checked within its own `(route, cabin, lead_time_bucket)` peer group (`n >= 10`).

---

### 2.3 Detection Results & Sample Identified Cases

#### Overall Summary (`22,722` Total Records)
* **Comparable Multi-Agency Offers (`±60 min`, exact departure):** `1,766`
* **Check A Flagged (Cross-Agency Same-Flight Markup):** `162` (`9.17%` of comparable offers)
* **Check B Flagged (Route-Cabin Extreme Peer Overpricing):** `63` (`33` confirmed even within the same `lead_time_bucket`)
* **Flagged by Both Checks:** `3`
* **Total Unique Suspected Records:** **`222`** (`0.98%` of dataset), exported to `outputs/tables/suspected_violations_samples.csv`.

#### Check A Time-Window Sensitivity
| Crawl Window | Comparable Offers | Flagged Markup Offers | Flagged Rate |
| :--- | ---: | ---: | ---: |
| `±30 min` | 903 | 62 | 6.87% |
| `±60 min` *(Primary)* | 1,766 | 162 | 9.17% |
| `±120 min` | 3,966 | 469 | 11.83% |

#### Agency Breakdown for Check A (`±60 min`)
| `Agancy` | Comparable Offers | Flagged Offers | Flagged Rate | Mean Markup vs. Peer Min | Max Markup |
| :--- | ---: | ---: | ---: | ---: | ---: |
| `al` | 672 | 96 | **14.29%** | +7.19% | +158.74% |
| `fl` | 325 | 36 | **11.08%** | +3.46% | +134.15% |
| `se` | 766 | 30 | **3.92%** | -2.64% | +236.00% |
| `sn` | 1 | 0 | 0.00% | 0.00% | 0.00% |
| `ti` | 2 | 0 | 0.00% | -2.48% | -0.57% |

**Key Pattern:** Agencies `al` (`14.29%`) and `fl` (`11.08%`) trigger excessive markup flags roughly **3× to 3.6× more often** than `se` (`3.92%`) when listing identical departures near-simultaneously.

#### Top Sample Cases — Check A (Cross-Agency Same-Flight Markup)
| `id` | `flight_date` | `dep_time` | `flight_Num` | `route` | `Airline` | Flagged `Agancy` | Flagged `price` | Lowest Peer (`Agancy`) | Peer `price` | Markup % | Time Diff (min) |
| ---: | :--- | :--- | ---: | :--- | ---: | :--- | ---: | :--- | ---: | ---: | ---: |
| `1937969` | `2026-11-11` | `07:00:00` | `4608` | `THR-BUZ` | `10` | `se` | 84,000,000 | `al` | 25,000,000 | +236.00% | 36.70 |
| `3126921` | `2026-11-11` | `23:45:00` | `171` | `MHD-THR` | `11` | `al` | 161,206,000 | `se` | 62,305,000 | +158.74% | 57.58 |
| `5348754` | `2026-11-15` | `15:00:00` | `2804` | `THR-MHD` | `23` | `al` | 164,136,000 | `se` | 67,450,000 | +143.34% | 42.52 |
| `4213845` | `2026-11-12` | `21:40:00` | `5630` | `MHD-THR` | `9` | `al` | 164,140,000 | `se` | 70,100,000 | +134.15% | 52.45 |
| `5338854` | `2026-11-14` | `18:20:00` | `5617` | `THR-MHD` | `9` | `fl` | 164,140,000 | `se` | 70,100,000 | +134.15% | 27.15 |
| `8608142` | `2026-11-17` | `13:40:00` | `3851` | `MHD-SYZ` | `14` | `al` | 192,128,000 | `se` | 83,182,000 | +130.97% | 24.07 |

#### Top Sample Cases — Check B (Route-Cabin Extreme Peer Overpricing, Lead-Time Confirmed)
| `id` | `flight_date` | `flight_Num` | `route` | `cabin` | `Agancy` | `price` | Segment Median | Ratio | Lead-Time Bucket | `aircraft` |
| ---: | :--- | ---: | :--- | :--- | :--- | ---: | ---: | ---: | :--- | :--- |
| `1937810` | `2026-11-10` | `6951` | `SVO-LED` | `Economy` | `se` | 1,259,700,946 | 150,741,530 | 8.36× | `Negative (<0h)` | `NaN` |
| `1937809` | `2026-11-10` | `6184` | `VKO-LED` | `Economy` | `se` | 1,255,318,041 | 196,493,121 | 6.39× | `Last-Minute (0-24h)` | `NaN` |
| `6028541` | `2026-11-15` | `6183` | `LED-VKO` | `Economy` | `se` | 1,256,082,783 | 198,926,660 | 6.31× | `Last-Minute (0-24h)` | `NaN` |
| `4233572` | `2026-11-13` | `6818` | `EVN-IKA` | `Economy` | `se` | 844,222,000 | 184,000,000 | 4.59× | `Last-Minute (0-24h)` | `Boeing 733` |
| `5835390` | `2026-11-15` | `2326` | `IST-ADB` | `Economy` | `se` | 886,873,954 | 239,703,981 | 3.70× | `Last-Minute (0-24h)` | `R32` |

*Domestic Iranian corridors also surfaced in Check B Top-10 routes by flagged count, led by `ABD-MHD` (`8` Economy cases, up to `220,130,000` vs. median `107,767,500`) and `AWZ-MHD` (`6` Business cases, `2` Economy cases).*

---

### 2.4 Method Limitations & Additional Data Required

1. **No Official Fare-Cap Reference Table:** Without official `CAO.IRI` maximum tariff limits per `(route, cabin, aircraft)`, our rules identify *relative* peer overpricing and cross-agency markups rather than legally verified cap violations. Notice that repeated figures like `164,140,000` on `MHD-THR` may represent standard/ceiling tariffs while lower `62M–70M` offers could be discounted promotional/charter seats.
2. **Missing Fare-Rule & Charter Indicators:** Two prices on the same `flight_Num` across agencies could partly reflect differing fare buckets (refundable vs. non-refundable, baggage allowance, or charter block vs. airline inventory).
3. **Connecting Itinerary Noise on Foreign Routes:** Aircraft codes like `R32` or `78D` (seen in `IST-ADB`) and missing aircraft metadata on `SVO-LED` suggest multi-leg/codeshare itineraries on non-Iranian routes rather than direct domestic flights, inflating Check B ratios.
4. **Stale / Negative Lead-Time Offers:** Case `1937810` (`8.36×` median) occurred in the `Negative (<0h)` bucket (`crawled_at > dep_datetime`), which may reflect stale cached listings or timezone offsets rather than purchasable tickets.
5. **Additional Data Needed for Definitive Enforcement:**
   - Official route-level price ceiling & floor schedules (`CAO.IRI` reference tariffs).
   - Fare basis, ticket type (`Scheduled` vs. `Charter`), refund/baggage conditions, and remaining seat counts.
   - Real-world mapping keys for `Agancy` (to verify licensing status) and `Airline_Code`.
   - Verified checkout-page prices (to confirm whether displayed prices include/exclude taxes and portal service fees).
   ---


## Part 3: Regulatory Monitoring Dashboard (`dashboard/app.py`)

### 3.1 Architecture & Tooling
An interactive, single-page regulatory dashboard was built using **`Python`**, **`Streamlit`**, and **`Plotly`** (`dashboard/app.py`). It reads the cleaned dataset (`data/processed/tickets_cleaned.csv`) via `@st.cache_data` for fast interactive filtering and displays prices in **Millions** of raw currency units (`price / 1,000,000`) for readability while preserving exact values in hover tooltips.

### 3.2 Interactive Filters (Sidebar)
The dashboard supports all four required regulatory filtering dimensions plus cabin segmentation:
1. **Time Range (`Flight Date Range`):** Date-range picker over `flight_date`.
2. **Flight Route (`route`):** Multi-select sorted by offer volume (`origin-dest`).
3. **Airline (`Airline_Code`):** Multi-select sorted numerically across all `45` airlines.
4. **Ticket-Selling Website (`Agancy`):** Multi-select across portals (`se`, `fl`, `al`, `sn`, `ti`).
5. **Cabin Class (`cabin` — Bonus Filter):** Allows isolating `Economy`, `Business`, or `PremiumEconomy` so higher-tier cabins never distort economy price benchmarks.

### 3.3 Key Performance Indicators (Top Summary Strip)
1. **Total Listed Offers:** Total crawled ticket records matching active filters.
2. **Distinct Flights:** Unique physical scheduled departures identified by `(flight_date, dep_time_str, flight_Num, route, Airline_Code)`—preventing multi-crawl multiplicity from being mistaken for flight capacity.
3. **Active Routes & Airlines:** Count of distinct routes and active carriers under the current selection.
4. **Median Ticket Price & IQR:** Robust central price (`Median`) alongside `P25–P75` interquartile range.
5. **Avg Distinct Prices / Flight:** Average number of unique price points offered per `(flight, cabin)` unit and the share of flights exhibiting multi-price dispersion (`>1` price).

### 3.4 Six Interactive Visualizations (One-Page 3×2 Grid)
1. **Supply Volume by Top 15 Routes (Grouped Horizontal Bar):** Compares *Distinct Flights* vs. *Total Crawled Offers* per route to distinguish true flight frequency from scraping density.
2. **Distinct Prices Offered per Flight (Bar Chart):** Displays the frequency distribution of `1`, `2`, `3`, `4`, and `5+` distinct prices offered per `(flight, cabin)` unit, highlighting dynamic repricing or cross-agency dispersion.
3. **Ticket Price Distribution Across Top 12 Routes (Horizontal Box Plot):** Compares route price medians, spreads, and outliers, color-coded separately by `cabin`.
4. **Airline Supply Comparison — Top 15 Airlines (Color-Encoded Bar Chart):** Ranks carriers by distinct flights supplied while encoding each airline's median ticket price via color intensity.
5. **Ticket-Selling Website (`Agancy`) Pricing Behavior (Dual-Panel Subplot):**
   - *Left:* Overall offer price distribution box plots per portal.
   - *Right:* Apples-to-apples cross-agency markup comparison showing each website's average `%` premium above the lowest competing price on identical `(flight, cabin)` listings within aligned `2-hour` crawl windows.
6. **Daily Flight Supply & Median Price Trend (Dual-Axis Bar + Line Chart):** Tracks daily distinct flight capacity alongside median ticket price across scheduled `flight_date`s.

### 3.5 How to Run Locally
```bash
pip install -r requirements.txt
streamlit run dashboard/app.py

```
---

## Part 4: Ticket Price Trend Analysis Approaching Departure

### 4.1 Analytical Methodology (`src/04_price_trend_analysis.py`)

To evaluate how ticket prices behave as departure approaches (`hours_to_flight -> 0`) without falling into route-mix or data-artifact traps, we structured the analysis as follows:
1. **Pre-Departure Filtering:** Isolated **`21,840` valid pre-departure listings (`96.12%`)** with `hours_to_flight >= 0` (spanning `0` to `189.0` hours / `7.9` days ahead), while explicitly excluding **`882` negative lead-time rows (`3.88%`)** where `crawled_at > dep_datetime`.
2. **Two-Level Evaluation:**
   - **Market-Wide Level:** Analyzed both **raw ticket prices** (`Economy` and `Business`) and a **Route-Cabin Normalized Price Index** (`price / median_price(route, cabin)`, where `1.00` = segment baseline) across 8 lead-time buckets (`>7d`, `5-7d`, `3-5d`, `2-3d`, `1-2d`, `12-24h`, `6-12h`, `0-6h`). Normalization removes *route-mix composition bias* (e.g., expensive international routes appearing more heavily in earlier buckets).
   - **Same-Flight Longitudinal Tracking:** Tracked **`5,351` unique flight-cabin units** (`12,856` observations) crawled across `>= 2` timestamps spanning `>= 2` hours (`max 179.4h`) to measure earliest-to-latest price direction and drift.
   - **Three Selected Routes Comparison:** Evaluated three high-coverage Economy corridors representing distinct market archetypes: **`MHD-THR`** (Domestic Trunk, `n=991`), **`SYZ-THR`** (Domestic Regional, `n=563`), and **`IST-IKA`** (International, `n=160`).

---

### 4.2 Market-Wide Lead-Time Findings

![Market-Wide Lead-Time Price Curves](../outputs/figures/part4_fig1_market_lead_time_raw_vs_normalized.png)

#### Market-Wide Economy Lead-Time Summary (`n = 17,955` valid Economy rows)
| Lead-Time Bucket | Offers (`n`) | Raw Median (`M`) | Raw `P25–P75` (`M`) | Normalized Median | Normalized Mean | Normalized `P90` |
| :--- | ---: | ---: | :---: | ---: | ---: | ---: |
| `>7d` | 598 | 130.01 | `105.95 – 200.00` | 1.041 | 1.104 | 1.416 |
| `5-7d` | 2,423 | 131.07 | `103.43 – 200.00` | 1.004 | 1.069 | 1.416 |
| `3-5d` | 2,410 | 130.94 | `100.00 – 223.36` | 1.000 | 1.041 | 1.418 |
| `2-3d` | 1,136 | 134.14 | `97.80 – 198.52` | 1.000 | 1.038 | 1.441 |
| `1-2d` | 1,943 | 137.62 | `100.00 – 210.64` | 1.000 | 1.047 | 1.459 |
| `12-24h` | 1,989 | 141.96 | `100.00 – 220.00` | 1.000 | 1.056 | 1.516 |
| `6-12h` | 1,554 | 140.41 | `96.91 – 200.00` | 1.000 | 1.052 | **1.530** |
| `0-6h` | 5,902 | **111.52** | `83.40 – 155.30` | **0.992** | 1.025 | 1.513 |

* **Q1 — How Does Price Change as Flight Time Approaches?**
  1. **Raw Median Drops in the Final 6 Hours (Composition + Discounting Effect):** Overall Economy median rises mildly from `130.01M` (`>7d`) to `141.96M` (`12-24h`), then drops sharply to **`111.52M`** in `0-6h` (`Business` similarly drops from `300.00M` at `5-7d` to `212.33M` at `0-6h`). This is largely driven by heavy short-haul domestic listing volume in `0-6h` (`n=5,902`) and last-minute seat clearance.
  2. **Last-Minute Market Polarization (Controlled for Route Mix):** When normalized by `(route, cabin)` baseline (**Figure 1B**), the market-wide **median stays virtually flat (`1.041 -> 1.000 -> 0.992`; Spearman `rho = +0.0831`)**, *but the price spread widens dramatically* near departure:
     - **Upper-tail surge:** Normalized `P90` climbs steadily from **`1.416×`** (`>7d`) to **`1.530×`** (`6-12h`), showing sharp last-minute premiums on high-demand flights.
     - **Lower-tail discounting:** The lower quartile (`P25`) falls below **`0.80×`** in `0-6h` (and raw Economy `P25` drops from `105.95M` to `83.40M`), reflecting last-minute distress discounts on unsold seats.

![Within-Flight Multi-Snapshot Repricing Trajectory](../outputs/figures/part4_fig2_within_flight_price_trajectory.png)

* **Same-Flight Multi-Snapshot Dynamics (`n = 5,351` flights, `span >= 2h`):**
  - Across `5,351` flights tracked over time (**Figure 2A**), prices **increased (`>+1%`) in `35.25%` (`1,886`)** of flights, remained **stable (`±1%`) in `35.45%` (`1,897`)**, and **decreased (`<-1%`) in `29.30%` (`1,568`)**.
  - Median total change is **`0.00%`**, whereas **mean total change is `+3.63%`** (peaking near `+9%` around `2-3d` in **Figure 2B**) because upward price jumps are larger in magnitude than downward discounts.
  - *Methodological Note:* Because individual agencies rarely appear more than once per flight in this dataset (only `8` same-agency repeats overall), `100.0%` of these `5,351` longitudinal trajectories span **multiple agencies (`Agancy`)** over time—meaning observed drift reflects a blend of temporal repricing and cross-agency pricing differences.

---

### 4.3 Route-Level Comparison: 3 Selected Routes & Top-12 Heatmap

![Three Selected Routes Lead-Time Comparison](../outputs/figures/part4_fig3_three_routes_comparison.png)

![Normalized Price Index Heatmap Across Top 12 Routes](../outputs/figures/part4_fig4_heatmap_route_leadtime.png)

![Continuous Lead-Time Scatter Across Three Selected Routes](../outputs/figures/part4_fig5_scatter_hours_vs_price_3routes.png)

* **Q2 — Is the Price Change Pattern Different Across Routes? Yes, Markedly:**
  1. **`MHD-THR` (Domestic Trunk, `n=991`, Spearman `rho = +0.1223`):** Median price peaks mid-window at `2-3d` (**`127.81M`**), drops to `93.57M` (`6-12h`), and recovers slightly to `102.41M` (`0-6h`). Crucially, **`P90` sits flat at `164.14M` across virtually every bucket**, forming a razor-sharp horizontal ceiling line in **Figure 5**—consistent with domestic regulated fare caps.
  2. **`SYZ-THR` (Domestic Regional, `n=563`, Spearman `rho = +0.0537`):** Declines steadily from `107.00M` (`>7d`) to `85.00M` (`1-2d`), **spikes sharply to `131.30M` in `6-12h`** (`1.32×` route median; `THR-SYZ` spikes even higher to `1.62×` in **Figure 4**), then drops back to `98.59M` (`0-6h`). Economy `P90` repeatedly hits a **`158.25M` ceiling** (**Figure 3 & Figure 5**).
  3. **`IST-IKA` (International Corridor, `n=160`, Spearman `rho = -0.0061`):** Operates in a much higher, **uncapped pricing regime**. Economy median fluctuates between `228.38M` and `275.99M` (peak `1-2d`), while `P90` surges up to **`410.18M`**, and `Business` fares scatter broadly between `~400M` and `~1,200M` (**Figure 5**) with no horizontal tariff cap.
  4. **Directional & Route-Type Divergence (Figure 4 Heatmap):** Looking across the Top 12 Economy routes confirms strong directional asymmetry:
     - **Classic Last-Minute Surge:** `THR-KIH` (outbound tourism route, `rho = -0.277`) stays cheap early (`0.83–0.89×` at `>2d`) and surges to **`1.16–1.20×`** inside `48 hours`.
     - **Last-Minute Discounting:** Inbound/regional corridors `KIH-THR` (`rho = +0.249`), `TBZ-THR` (`rho = +0.329`), and `THR-TBZ` (`rho = +0.238`) consistently fall to **`0.80–0.88×`** in the final `6 hours`.

---

### 4.4 Key Notable Takeaways for Regulators
1. **A Single Market Average Hides Two Opposite Last-Minute Risks:** Regulators monitoring only market-wide medians (`~1.00`) would miss simultaneous last-minute upper-tail surges (`P90 = 1.53×`) and off-peak seat dumping (`P25 < 0.80×`).
2. **Visible Regulatory Ceilings on Domestic vs. Uncapped International Routes:** Scatter plots (**Figure 5**) directly reveal strict horizontal Economy price ceilings on domestic routes (`164.14M` on `MHD-THR`, `158.25M` on `SYZ-THR`), whereas international routes (`IST-IKA`) exhibit wide, uncapped dispersion.
3. **Critical `6–12h` Surge Window:** Several major domestic corridors (`THR-SYZ` `1.62×`, `KER-THR` `1.38×`, `SYZ-THR` `1.32×`) experience their sharpest price jump `6–12 hours` before takeoff—identifying a prime target window for automated regulatory monitoring.

---

## Part 5: Anomaly & Unusual Behavior Detection Using Machine Learning

### 5.1 Definition of Unusual Behavior
Rather than flagging only simple high-price threshold breaches (covered in Part 2), this section defines **unusual behavior** as **multivariate pricing and timing anomalies**—ticket offers whose behavior deviates jointly from peers across route, cabin, airline, booking lead time, and same-flight listings. This captures four distinct anomaly behaviors:
1. **Extreme High-Price Spikes:** Fares far above route-cabin and lead-time norms.
2. **Abnormal Low-Price / Underpricing Outliers:** Suspiciously cheap fares (`<= 0.60×` route median) that may signal bait pricing, dumping, or data-entry errors.
3. **Multivariate Airline / Peer Divergence:** Offers that appear moderate against overall route medians but diverge sharply when evaluated jointly against carrier baselines and competing offers on the exact same flight.
4. **Negative Lead-Time + Price Anomalies:** Stale or clock-shifted offers (`crawled_at > dep_datetime`) paired with extreme price distortions.

---

### 5.2 Input Features & Model Selection (`src/05_anomaly_detection.py`)

#### Engineered Input Features (`6` Contextual Features)
Feeding raw `price` or raw `route` categories into a model would falsely isolate legitimate high-fare international routes (`IST-DXB`) or rare categories. Therefore, six scale-invariant contextual features were engineered and standardized with `StandardScaler`:
1. **`log_ratio_route_cabin`:** $\ln(\text{price} / \text{median}_{\text{route, cabin}})$ — measures symmetric relative price deviation (both high spikes and deep underpricing) within exact route and cabin.
2. **`robust_z_route_cabin`:** $(\text{price} - \text{median}_{\text{route, cabin}}) / \text{scale}$, using `1.4826 × MAD` (with `IQR` fallback and a `5%` minimum scale floor to prevent numerical blowups on fixed-tariff corridors).
3. **`log_ratio_airline_cabin`:** $\ln(\text{price} / \text{median}_{\text{Airline, cabin}})$ — captures fare deviations relative to the operating carrier's own pricing level.
4. **`log_ratio_route_leadtime`:** $\ln(\text{price} / \text{median}_{\text{route, cabin, lead\_bucket}})$ — accounts for booking lead time (`>3d`, `1-3d`, `6-24h`, `0-6h`, `<0h`) so normal last-minute shifts are not misclassified.
5. **`log_same_flight_ratio`:** $\ln(\text{price} / \min\text{price}_{\text{same flight, cabin}})$ — measures price spread across offers on the exact same flight (`0` for single-offer flights).
6. **`hours_to_flight`:** Continuous hours remaining until scheduled departure.

#### Why `Isolation Forest`?
We selected **`IsolationForest(n_estimators=300, contamination=0.01, random_state=42)`** from `scikit-learn`:
- **How it works:** An unsupervised ensemble of `300` randomized decision trees that recursively partition the 6-dimensional feature space. Normal observations lie in dense regions and require many random splits to isolate (long path length), whereas unusual observations sit in sparse regions and get isolated in very few splits (short path length, yielding negative `decision_function` scores).
- **Why it fits this problem:** (1) Requires **no ground-truth fraud labels**, (2) makes **no Gaussian distribution assumptions** (critical for heavily skewed airfares), (3) detects **both upper-tail spikes and lower-tail/multivariate anomalies**, and (4) provides continuous severity scores for ranking audit priorities.

---

### 5.3 Implementation Outputs & Visual Analysis

![Isolation Forest Score Distribution & Behavior Breakdown](../outputs/figures/part5_fig1_anomaly_score_distribution.png)

![Multivariate Anomaly Separation Scatter](../outputs/figures/part5_fig2_multivariate_anomaly_scatter.png)

* **Detection Summary (`22,722` offers evaluated):**
  - Flagged **`228` anomalies (`1.00%`)** at decision-score cutoff **`0.0000`** (`anomaly_score < 0`), exported to `outputs/tables/detected_anomalies.csv`.
  - **Behavioral Mix (Figure 1B):** `137` Extreme High-Price Spikes (`60.09%`), `63` Abnormal Low-Price / Underpricing (`27.63%`), `22` Multivariate Airline / Peer Divergences (`9.65%`), and `6` Negative Lead-Time + Price Anomalies (`2.63%`).

![ML Anomaly Rate by Website and Top 10 Routes](../outputs/figures/part5_fig3_anomalies_by_agency_and_routes.png)

* **Breakdown by Cabin & Website (`Agancy`):**
  - **By Cabin:** `Business` (`44 / 3,940` = `1.12%`), `Economy` (`184 / 18,743` = `0.98%`), `PremiumEconomy` (`0 / 39` = `0.00%`).
  - **By Portal (Figure 3A):** `se` (`137 / 12,118` = `1.13%`), `al` (`39 / 3,531` = `1.10%`), `fl` (`52 / 7,054` = `0.74%`), while `sn` (`0/13`) and `ti` (`0/6`) had zero anomalies due to minimal sample size.
  - **Top Anomalous Routes (Figure 3B):** `KIH-THR` (`16`), `IST-ADB` (`15`), `AYT-IST` (`9`), `ECN-IST` (`8`), `BUZ-THR` (`8`), `IST-DXB` (`7`), `MHD-SYZ` (`7`), `MHD-AWZ` (`7`), `AWZ-MHD` (`6`), `PGU-THR` (`6`).

---

### 5.4 Sample Detected Anomalies (`8` Representative High-Severity Cases)

| `id` | `route` | `cabin` | `Airline` | `Agancy` | `price` (`M`) | Route Median (`M`) | Ratio | `hours_to_flight` | Segment `n` | Score | Category & Top Feature Drivers (`SD`) |
| ---: | :--- | :--- | ---: | :--- | ---: | ---: | ---: | ---: | ---: | ---: | :--- |
| `7429582` | `IST-AUH` | `Economy` | `16` | `se` | 6,851.7 | 1,216.0 | 5.63× | 176.0 | 4 | -0.1130 | **High-Price Spike:** `log_ratio_route_leadtime (+6.3 SD)`; `log_ratio_route_cabin (+6.0 SD)` |
| `1937809` | `VKO-LED` | `Economy` | `33` | `se` | 1,255.3 | 196.5 | 6.39× | 0.5 | 32 | -0.0919 | **High-Price Spike:** `robust_z_route_cabin (+15.4 SD)`; `log_ratio_route_cabin (+6.4 SD)` |
| `4976100` | `AWZ-MHD` | `Economy` | `8` | `al` | 209.8 | 92.2 | 2.27× | 24.6 | 138 | -0.0917 | **High-Price Spike:** `log_same_flight_ratio (+6.3 SD)`; `robust_z_route_cabin (+5.1 SD)` |
| `6028541` | `LED-VKO` | `Economy` | `33` | `se` | 1,256.1 | 198.9 | 6.31× | 5.4 | 51 | -0.0911 | **High-Price Spike:** `robust_z_route_cabin (+14.0 SD)`; `log_ratio_route_leadtime (+6.8 SD)` |
| `1937810` | `SVO-LED` | `Economy` | `33` | `se` | 1,259.7 | 150.7 | 8.36× | -0.5 | 65 | -0.0886 | **Negative Lead-Time + Price:** `robust_z_route_cabin (+9.6 SD)`; `log_ratio_route_cabin (+7.4 SD)` |
| `9073282` | `MHD-AWZ` | `Economy` | `8` | `al` | 209.8 | 98.9 | 2.12× | 2.1 | 138 | -0.0829 | **High-Price Spike:** `log_same_flight_ratio (+7.6 SD)`; `log_ratio_route_leadtime (+3.2 SD)` |
| `4233572` | `EVN-IKA` | `Economy` | `17` | `se` | 844.2 | 184.0 | 4.59× | 23.3 | 55 | -0.0788 | **High-Price Spike:** `robust_z_route_cabin (+8.1 SD)`; `log_ratio_route_leadtime (+5.9 SD)` |
| `9113257` | `AWZ-MHD` | `Economy` | `25` | `fl` | 205.4 | 92.2 | 2.23× | 29.0 | 138 | -0.0764 | **High-Price Spike:** `log_same_flight_ratio (+5.3 SD)`; `robust_z_route_cabin (+4.9 SD)` |

*(Beyond the extreme high-price cases above, `Isolation Forest` also flagged `63` severe low-price outliers sitting down to `-1.6` in log-ratio space—around `0.20×–0.35×` route median—and `22` multivariate peer divergences visible in **Figure 2**.)*

---

### 5.5 Interpretation & Initial Validity Assessment

![Feature Separation and Cross-Validation Overlap](../outputs/figures/part5_fig4_feature_drivers_and_overlap.png)

1. **Strong Feature-Level Separation (Figure 4A):** Flagged anomalies exhibit dramatically higher mean standardized deviations than normal offers across all five pricing/peer features—led by `robust_z_route_cabin` (`~4.6 SD` vs. `~0.5 SD`), `log_ratio_route_leadtime` (`~3.0 SD`), `log_ratio_route_cabin` (`~2.95 SD`), and `log_same_flight_ratio` (`~2.0 SD`)—confirming the model relies on genuine economic/peer deviations rather than timing noise (`hours_to_flight` is balanced at `~1.0` vs. `~0.85 SD`).
2. **High Peer Support (`91.2%` Well-Supported):** `208` out of `228` flagged anomalies (`91.2%`) come from `(route, cabin)` segments with **`>= 10` peer offers** (such as `AWZ-MHD` and `MHD-AWZ` with `n=138`), while only **`6` cases (`2.6%`)** occur in sparse `<5`-offer segments (like `7429582` on `IST-AUH` with `n=4`, which should be treated with lower confidence).
3. **Cross-Validation with Part 2 Rules (Figure 4B):** `39` records were independently flagged by **both** `Isolation Forest` and Part 2's regulatory rules (`AWZ-MHD`, `EVN-IKA`, `VKO-LED`, `SVO-LED`, etc.), validating strong agreement on the highest-risk overpricing cases. Meanwhile, `189` new cases were discovered exclusively by ML (low-price outliers, negative lead-time distortions, and multivariate peer divergences), whereas `183` moderate cross-agency markups (`~20–50%`) remained specific to Part 2's exact same-flight comparison rule.
4. **Domain Validity Caveat:** On foreign routes (`VKO-LED`, `SVO-LED`, `IST-ADB`), extreme high prices (`4×–8×`) may reflect multi-leg connecting itineraries or partner-airline fares rather than regulatory violations—reinforcing why human review and itinerary metadata (direct vs. multi-stop) should accompany ML triage in production.