"""
Step 3: Non-destructive data cleaning, Persian-to-English translation, and structuring.
This script reads the raw Excel file (read-only), applies transparent formatting
and standardization rules without deleting or altering underlying values,
saves the structured dataset to data/processed/tickets_cleaned.csv,
and logs every single transformation to outputs/tables/cleaning_change_log.md.
"""

import re
from pathlib import Path
import pandas as pd


# Define project paths relative to this script's location
PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_PATH = PROJECT_ROOT / "data" / "raw" / "Data(5).xlsx"
PROCESSED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "tickets_cleaned.csv"
CHANGE_LOG_PATH = PROJECT_ROOT / "outputs" / "tables" / "cleaning_change_log.md"

# Regex pattern to verify no Persian/Arabic text remains after translation
PERSIAN_REGEX = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")

# Exact 1-to-1 literal English translations for the 26 Persian/Arabic aircraft strings
PERSIAN_TO_ENGLISH_AIRCRAFT = {
    "بوئينگ 737": "Boeing 737",
    "اِيرباس 320": "Airbus A320",
    "بوئينگ اِم دي": "Boeing MD",
    "ايرباس321 نئو": "Airbus A321neo",
    "فوکر 100": "Fokker 100",
    "اِمبرائر": "Embraer",
    "اِيرباس 321": "Airbus A321",
    "بوئينگ 735": "Boeing 735",
    "اِيرباس 310": "Airbus A310",
    "بُمباردير": "Bombardier",
    "اِيرباس 300-600": "Airbus A300-600",
    "بوئينگ": "Boeing",
    "بوئينگ 733": "Boeing 733",
    "اِيرباس 330": "Airbus A330",
    "اِيرباس 319": "Airbus A319",
    "بي اِي اي 146": "BAe 146",
    "بوئينگ737-": "Boeing 737",
    "بوئينگ 737-800": "Boeing 737-800",
    "بويينگ 737-300": "Boeing 737-300",
    "بوئينگ 737-900": "Boeing 737-900",
    "اِيرباس 300": "Airbus A300",
    "بوئينگ 734": "Boeing 734",
    "بويينگ 737": "Boeing 737",
    "بوئينگ 777": "Boeing 777",
    "بوئينگ 707": "Boeing 707",
    "امبرائر": "Embraer",
}

# Case-standardization map for cabin classes (preserves actual class distinctions)
CABIN_CASE_MAP = {
    "economy": "Economy",
    "ECONOMY": "Economy",
    "Economy": "Economy",
    "business": "Business",
    "BUSINESS": "Business",
    "Business": "Business",
    "PremiumEconomy": "PremiumEconomy",
}


def clean_and_structure() -> None:
    """Read raw data, apply logged structuring rules, and export clean CSV + log."""
    if not RAW_DATA_PATH.exists():
        raise FileNotFoundError(f"Raw data file not found at: {RAW_DATA_PATH}")

    PROCESSED_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    CHANGE_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Load raw Excel file (read-only; source file is never modified)
    df = pd.read_excel(RAW_DATA_PATH, sheet_name="Tickets", engine="openpyxl")
    initial_rows, initial_cols = df.shape

    log_lines = [
        "# Data Cleaning & Structuring Change Log",
        "",
        f"- **Source File (Unmodified):** `{RAW_DATA_PATH.relative_to(PROJECT_ROOT)}`",
        f"- **Output File:** `{PROCESSED_DATA_PATH.relative_to(PROJECT_ROOT)}`",
        f"- **Initial Shape:** `{initial_rows:,}` rows x `{initial_cols}` columns",
        "- **Rows Dropped:** `0` (all original records preserved)",
        "",
    ]

    # -------------------------------------------------------------------------
    # 1. Trim leading/trailing whitespace on string columns
    # -------------------------------------------------------------------------
    log_lines.append("## 1. Whitespace Trimming on Text Columns")
    text_cols = ["Agancy", "origin", "dest", "cabin", "aircraft"]
    trimmed_any = False
    for col in text_cols:
        non_null_mask = df[col].notna()
        before_vals = df.loc[non_null_mask, col].astype(str)
        after_vals = before_vals.str.strip()
        changed_count = int((before_vals != after_vals).sum())
        if changed_count > 0:
            trimmed_any = True
            df.loc[non_null_mask, col] = after_vals
            log_lines.append(f"- `{col}`: trimmed whitespace in `{changed_count:,}` rows.")
    if not trimmed_any:
        log_lines.append("- No leading/trailing whitespace differences found.")
    log_lines.append("")

    # -------------------------------------------------------------------------
    # 2. Standardize capitalization in `cabin`
    # -------------------------------------------------------------------------
    log_lines.append("## 2. Cabin Class Case Standardization (`cabin`)")
    cabin_before = df["cabin"].copy()
    df["cabin"] = df["cabin"].map(lambda x: CABIN_CASE_MAP.get(x, x))
    cabin_changed_mask = cabin_before != df["cabin"]
    log_lines.append(f"- Total rows standardized: `{int(cabin_changed_mask.sum()):,}`")
    if cabin_changed_mask.any():
        changes = (
            pd.DataFrame({"before": cabin_before[cabin_changed_mask], "after": df.loc[cabin_changed_mask, "cabin"]})
            .value_counts()
            .reset_index(name="row_count")
        )
        for _, row in changes.iterrows():
            log_lines.append(f"  - `{row['before']}` -> `{row['after']}` (`{row['row_count']:,}` rows)")
    log_lines.append("")

    # -------------------------------------------------------------------------
    # 3. Translate Persian/Arabic values in `aircraft` to English
    # -------------------------------------------------------------------------
    log_lines.append("## 3. Persian-to-English Translation (`aircraft`)")
    aircraft_before = df["aircraft"].copy()
    non_null_air = df["aircraft"].notna()
    df.loc[non_null_air, "aircraft"] = df.loc[non_null_air, "aircraft"].replace(PERSIAN_TO_ENGLISH_AIRCRAFT)

    translated_mask = non_null_air & (aircraft_before != df["aircraft"])
    log_lines.append(f"- Total rows translated from Persian to English: `{int(translated_mask.sum()):,}`")

    translation_summary = (
        pd.DataFrame({"persian_original": aircraft_before[translated_mask], "english_translated": df.loc[translated_mask, "aircraft"]})
        .value_counts()
        .reset_index(name="row_count")
    )
    log_lines.append("| Original Persian Value | English Translation | Row Count |")
    log_lines.append("| :--- | :--- | ---: |")
    for _, row in translation_summary.iterrows():
        log_lines.append(f"| `{row['persian_original']}` | `{row['english_translated']}` | {row['row_count']:,} |")

    # Verify zero Persian/Arabic characters remain anywhere in the dataset
    remaining_persian = 0
    for col in df.columns:
        remaining_persian += int(df[col].dropna().astype(str).apply(lambda v: bool(PERSIAN_REGEX.search(v))).sum())
    log_lines.append(f"- Remaining Persian/Arabic cells across entire dataset after translation: `{remaining_persian}`")
    log_lines.append("")

    # -------------------------------------------------------------------------
    # 4. Structure `flight_Num` as nullable integer (`Int64`)
    # -------------------------------------------------------------------------
    log_lines.append("## 4. Data Type Structuring (`flight_Num`)")
    non_null_fnum = df["flight_Num"].dropna()
    all_whole_numbers = bool((non_null_fnum % 1 == 0).all())
    if not all_whole_numbers:
        raise ValueError("Found non-integer values in flight_Num; cannot safely convert to Int64.")
    df["flight_Num"] = df["flight_Num"].astype("Int64")
    log_lines.append(
        f"- Verified all `{len(non_null_fnum):,}` non-null `flight_Num` values are exact integers "
        f"and converted type from `float64` to nullable `Int64` (preserving `{df['flight_Num'].isna().sum():,}` missing values)."
    )
    log_lines.append("")

    # -------------------------------------------------------------------------
    # 5. Parse time strings and add structured analytical columns (non-destructive)
    # -------------------------------------------------------------------------
    log_lines.append("## 5. Added Derived Structural Columns (Original Columns Preserved)")

    # Standardize dep_time and arr_time as clean HH:MM:SS strings
    df["dep_time_str"] = df["dep_time"].astype(str).str.strip()
    df["arr_time_str"] = df["arr_time"].astype(str).str.strip()

    # Combine flight_date + dep_time_str into full departure timestamp
    df["dep_datetime"] = pd.to_datetime(
        df["flight_date"].dt.strftime("%Y-%m-%d") + " " + df["dep_time_str"],
        errors="coerce",
    )
    failed_dep_dt = int(df["dep_datetime"].isna().sum())

    # Compute time remaining until departure (in hours and days)
    df["hours_to_flight"] = (df["dep_datetime"] - df["crawled_at"]).dt.total_seconds() / 3600.0
    df["days_to_flight"] = df["hours_to_flight"] / 24.0

    # Create standardized route column (e.g., THR-MHD)
    df["route"] = df["origin"].astype(str) + "-" + df["dest"].astype(str)

    # Create non-destructive quality flag columns (no rows removed)
    df["flag_negative_lead_time"] = df["hours_to_flight"] < 0
    df["flag_same_origin_dest"] = df["origin"] == df["dest"]
    df["flag_aircraft_def_or_missing"] = df["aircraft"].isna() | (df["aircraft"] == "DEF")

    log_lines.append("- `dep_time_str` & `arr_time_str`: standardized `HH:MM:SS` text representation.")
    log_lines.append(f"- `dep_datetime`: combined `flight_date` + `dep_time_str` (failed parses: `{failed_dep_dt}`).")
    log_lines.append("- `hours_to_flight` & `days_to_flight`: time difference `dep_datetime - crawled_at`.")
    log_lines.append("- `route`: constructed as `origin-dest` (e.g., `THR-MHD`).")
    log_lines.append("- `flag_negative_lead_time`: boolean flag where `crawled_at > dep_datetime` "
                     f"(`{int(df['flag_negative_lead_time'].sum()):,}` rows).")
    log_lines.append("- `flag_same_origin_dest`: boolean flag where `origin == dest` "
                     f"(`{int(df['flag_same_origin_dest'].sum()):,}` rows).")
    log_lines.append("- `flag_aircraft_def_or_missing`: boolean flag where `aircraft` is `NaN` or `'DEF'` "
                     f"(`{int(df['flag_aircraft_def_or_missing'].sum()):,}` rows).")
    log_lines.append("")

    # -------------------------------------------------------------------------
    # 6. Summary of final structured dataset
    # -------------------------------------------------------------------------
    log_lines.append("## 6. Final Structured Dataset Summary")
    log_lines.append(f"- **Final Shape:** `{len(df):,}` rows x `{len(df.columns)}` columns")
    log_lines.append(f"- **Unique Routes:** `{df['route'].nunique():,}`")
    log_lines.append(f"- **Unique `aircraft` Values (after Persian translation):** `{df['aircraft'].nunique(dropna=True):,}`")
    log_lines.append(f"- **Unique `cabin` Values:** `{sorted(df['cabin'].unique().tolist())}`")
    log_lines.append("")

    # Export clean structured CSV and Markdown change log
    df.to_csv(PROCESSED_DATA_PATH, index=False, encoding="utf-8")
    CHANGE_LOG_PATH.write_text("\n".join(log_lines), encoding="utf-8")

    print("Cleaning & structuring completed successfully!")
    print(f"Cleaned dataset saved to: {PROCESSED_DATA_PATH}")
    print(f"Change log saved to: {CHANGE_LOG_PATH}")
    print(f"Final shape: {df.shape[0]:,} rows x {df.shape[1]} columns")


if __name__ == "__main__":
    clean_and_structure()