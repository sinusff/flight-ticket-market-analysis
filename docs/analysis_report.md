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