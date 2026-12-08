# Data Cleaning & Structuring Change Log

- **Source File (Unmodified):** `data\raw\Data(5).xlsx`
- **Output File:** `data\processed\tickets_cleaned.csv`
- **Initial Shape:** `22,722` rows x `13` columns
- **Rows Dropped:** `0` (all original records preserved)

## 1. Whitespace Trimming on Text Columns
- `aircraft`: trimmed whitespace in `106` rows.

## 2. Cabin Class Case Standardization (`cabin`)
- Total rows standardized: `24`
  - `ECONOMY` -> `Economy` (`11` rows)
  - `economy` -> `Economy` (`9` rows)
  - `business` -> `Business` (`2` rows)
  - `BUSINESS` -> `Business` (`2` rows)

## 3. Persian-to-English Translation (`aircraft`)
- Total rows translated from Persian to English: `7,329`
| Original Persian Value | English Translation | Row Count |
| :--- | :--- | ---: |
| `بوئينگ 737` | `Boeing 737` | 2,671 |
| `اِيرباس 320` | `Airbus A320` | 905 |
| `بوئينگ اِم دي` | `Boeing MD` | 500 |
| `ايرباس321 نئو` | `Airbus A321neo` | 451 |
| `فوکر 100` | `Fokker 100` | 391 |
| `اِمبرائر` | `Embraer` | 390 |
| `اِيرباس 321` | `Airbus A321` | 344 |
| `بوئينگ 735` | `Boeing 735` | 321 |
| `اِيرباس 310` | `Airbus A310` | 235 |
| `بُمباردير` | `Bombardier` | 217 |
| `اِيرباس 300-600` | `Airbus A300-600` | 188 |
| `بوئينگ` | `Boeing` | 171 |
| `بوئينگ 733` | `Boeing 733` | 167 |
| `اِيرباس 330` | `Airbus A330` | 161 |
| `اِيرباس 319` | `Airbus A319` | 106 |
| `بي اِي اي 146` | `BAe 146` | 51 |
| `بوئينگ737-` | `Boeing 737` | 17 |
| `بوئينگ 737-800` | `Boeing 737-800` | 16 |
| `بويينگ 737-300` | `Boeing 737-300` | 8 |
| `بوئينگ 737-900` | `Boeing 737-900` | 5 |
| `اِيرباس 300` | `Airbus A300` | 4 |
| `بوئينگ 734` | `Boeing 734` | 4 |
| `بويينگ 737` | `Boeing 737` | 2 |
| `بوئينگ 777` | `Boeing 777` | 2 |
| `بوئينگ 707` | `Boeing 707` | 1 |
| `امبرائر` | `Embraer` | 1 |
- Remaining Persian/Arabic cells across entire dataset after translation: `0`

## 4. Data Type Structuring (`flight_Num`)
- Verified all `22,630` non-null `flight_Num` values are exact integers and converted type from `float64` to nullable `Int64` (preserving `92` missing values).

## 5. Added Derived Structural Columns (Original Columns Preserved)
- `dep_time_str` & `arr_time_str`: standardized `HH:MM:SS` text representation.
- `dep_datetime`: combined `flight_date` + `dep_time_str` (failed parses: `0`).
- `hours_to_flight` & `days_to_flight`: time difference `dep_datetime - crawled_at`.
- `route`: constructed as `origin-dest` (e.g., `THR-MHD`).
- `flag_negative_lead_time`: boolean flag where `crawled_at > dep_datetime` (`882` rows).
- `flag_same_origin_dest`: boolean flag where `origin == dest` (`0` rows).
- `flag_aircraft_def_or_missing`: boolean flag where `aircraft` is `NaN` or `'DEF'` (`3,300` rows).

## 6. Final Structured Dataset Summary
- **Final Shape:** `22,722` rows x `22` columns
- **Unique Routes:** `641`
- **Unique `aircraft` Values (after Persian translation):** `189`
- **Unique `cabin` Values:** `['Business', 'Economy', 'PremiumEconomy']`
