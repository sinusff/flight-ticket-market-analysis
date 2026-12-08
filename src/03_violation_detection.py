"""
Step 5 (Part 2): High-Precision Violation Detection — Suspected Overpricing & Cross-Agency Markup.
Reads the cleaned dataset (data/processed/tickets_cleaned.csv) and applies two
rigorous, transparent checks without modifying any underlying data:

  Check A — Cross-Agency Same-Flight Markup:
    Compares each offer strictly against OTHER agencies (Agancy != current Agancy)
    listing the exact same flight (flight_date, dep_time_str, flight_Num, origin, dest,
    cabin, Airline_Code) within a tight +/- 60-minute crawl window (with sensitivity
    checks at +/- 30m and +/- 120m).
    Flags offers priced >= 20% AND >= 10,000,000 higher than the competing agency's minimum offer.

  Check B — Route-Cabin Extreme Peer Overpricing:
    Evaluates offers against peer listings on the same (route, cabin) segment (min n = 15),
    flagging offers >= 2.0x the segment median AND above Tukey's extreme fence (Q3 + 3.0 * IQR).
    Also checks whether the offer remains an extreme outlier within its own lead_time_bucket.

Exports:
  - outputs/tables/violation_detection_summary.md
  - outputs/tables/suspected_violations_samples.csv
"""

from pathlib import Path
import numpy as np
import pandas as pd


# Define project paths
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "tickets_cleaned.csv"
SUMMARY_MD_PATH = PROJECT_ROOT / "outputs" / "tables" / "violation_detection_summary.md"
SAMPLES_CSV_PATH = PROJECT_ROOT / "outputs" / "tables" / "suspected_violations_samples.csv"

# Check A parameters (Cross-Agency Markup)
PRIMARY_WINDOW_MINUTES = 60
SENSITIVITY_WINDOWS_MINUTES = [30, 60, 120]
AGENCY_MARKUP_PCT_THRESHOLD = 20.0
AGENCY_MARKUP_ABS_THRESHOLD = 10_000_000

# Check B parameters (Route-Cabin Extreme Peer Overpricing)
MIN_SEGMENT_SIZE = 15
MEDIAN_MULTIPLIER_THRESHOLD = 2.0
IQR_MULTIPLIER = 3.0
MIN_BUCKET_SIZE = 10


def assign_lead_time_bucket(hours: float) -> str:
    """Categorize hours_to_flight into interpretable booking lead-time buckets."""
    if pd.isna(hours):
        return "Unknown"
    if hours < 0:
        return "Negative (<0h)"
    if hours <= 24:
        return "Last-Minute (0-24h)"
    if hours <= 72:
        return "Short-Term (24-72h)"
    if hours <= 168:
        return "Mid-Term (3-7d)"
    return "Advance (>7d)"


def detect_cross_agency_markup(df: pd.DataFrame, window_minutes: int = PRIMARY_WINDOW_MINUTES) -> pd.DataFrame:
    """
    Compare each offer strictly against competing agencies (Agancy != current Agancy)
    on the exact same flight, departure time, and cabin within +/- window_minutes of crawled_at.
    """
    window_seconds = window_minutes * 60
    result = pd.DataFrame(index=df.index)
    result["other_agency_count"] = 0
    result["other_min_price"] = np.nan
    result["other_min_agency"] = pd.NA
    result["other_time_diff_min"] = np.nan
    result["markup_pct_vs_other_min"] = np.nan
    result["markup_abs_vs_other_min"] = np.nan
    result["flag_cross_agency_markup"] = False

    # Restrict to valid flight numbers
    valid_df = df[df["flight_Num"].notna()].copy()
    valid_df["_crawl_sec"] = (valid_df["crawled_at"] - pd.Timestamp("1970-01-01")).dt.total_seconds()

    # Include dep_time_str to guarantee exact matching departure schedules
    flight_key = ["flight_date", "dep_time_str", "flight_Num", "origin", "dest", "cabin", "Airline_Code"]

    for _, group in valid_df.groupby(flight_key, sort=False):
        if group["Agancy"].nunique() < 2:
            continue

        indices = group.index.to_numpy()
        times = group["_crawl_sec"].to_numpy()
        prices = group["price"].to_numpy()
        agencies = group["Agancy"].to_numpy()

        for i in range(len(group)):
            # Strictly compare against OTHER agencies within +/- window_seconds
            other_mask = (np.abs(times - times[i]) <= window_seconds) & (agencies != agencies[i])
            if not np.any(other_mask):
                continue

            other_prices = prices[other_mask]
            other_agencies = agencies[other_mask]
            other_times = times[other_mask]

            min_pos = int(np.argmin(other_prices))
            min_price = float(other_prices[min_pos])
            if min_price <= 0:
                continue

            min_agency = str(other_agencies[min_pos])
            time_diff_min = abs(float(times[i]) - float(other_times[min_pos])) / 60.0
            abs_diff = float(prices[i]) - min_price
            markup_pct = (abs_diff / min_price) * 100.0

            idx = indices[i]
            result.at[idx, "other_agency_count"] = int(len(set(other_agencies)))
            result.at[idx, "other_min_price"] = min_price
            result.at[idx, "other_min_agency"] = min_agency
            result.at[idx, "other_time_diff_min"] = round(time_diff_min, 2)
            result.at[idx, "markup_pct_vs_other_min"] = round(markup_pct, 2)
            result.at[idx, "markup_abs_vs_other_min"] = abs_diff

            if markup_pct >= AGENCY_MARKUP_PCT_THRESHOLD and abs_diff >= AGENCY_MARKUP_ABS_THRESHOLD:
                result.at[idx, "flag_cross_agency_markup"] = True

    return result


def detect_route_cabin_overpricing(df: pd.DataFrame) -> pd.DataFrame:
    """
    Detect extreme upper-tail pricing within (route, cabin) segments,
    plus a lead-time-adjusted confirmation check within (route, cabin, lead_time_bucket).
    """
    work = df[["route", "cabin", "lead_time_bucket", "price"]].copy()

    seg_stats = (
        work.groupby(["route", "cabin"], as_index=False)["price"]
        .agg(
            segment_count="count",
            segment_median="median",
            segment_q1=lambda s: s.quantile(0.25),
            segment_q3=lambda s: s.quantile(0.75),
        )
    )
    seg_stats["segment_iqr"] = seg_stats["segment_q3"] - seg_stats["segment_q1"]
    seg_stats["segment_upper_fence"] = seg_stats["segment_q3"] + (IQR_MULTIPLIER * seg_stats["segment_iqr"])

    bucket_stats = (
        work.groupby(["route", "cabin", "lead_time_bucket"], as_index=False)["price"]
        .agg(
            bucket_count="count",
            bucket_median="median",
            bucket_q1=lambda s: s.quantile(0.25),
            bucket_q3=lambda s: s.quantile(0.75),
        )
    )
    bucket_stats["bucket_iqr"] = bucket_stats["bucket_q3"] - bucket_stats["bucket_q1"]
    bucket_stats["bucket_upper_fence"] = bucket_stats["bucket_q3"] + (IQR_MULTIPLIER * bucket_stats["bucket_iqr"])

    merged = work.merge(seg_stats, on=["route", "cabin"], how="left")
    merged = merged.merge(bucket_stats, on=["route", "cabin", "lead_time_bucket"], how="left")
    merged.index = df.index

    merged["ratio_to_segment_median"] = (merged["price"] / merged["segment_median"]).round(2)
    merged["ratio_to_bucket_median"] = (merged["price"] / merged["bucket_median"]).round(2)

    merged["flag_route_cabin_overpricing"] = (
        (merged["segment_count"] >= MIN_SEGMENT_SIZE)
        & (merged["ratio_to_segment_median"] >= MEDIAN_MULTIPLIER_THRESHOLD)
        & (merged["price"] > merged["segment_upper_fence"])
    )

    merged["confirmed_within_lead_time_bucket"] = (
        merged["flag_route_cabin_overpricing"]
        & (merged["bucket_count"] >= MIN_BUCKET_SIZE)
        & (merged["ratio_to_bucket_median"] >= MEDIAN_MULTIPLIER_THRESHOLD)
        & (merged["price"] > merged["bucket_upper_fence"])
    )

    cols = [
        "segment_count",
        "segment_median",
        "segment_upper_fence",
        "ratio_to_segment_median",
        "bucket_count",
        "bucket_median",
        "ratio_to_bucket_median",
        "flag_route_cabin_overpricing",
        "confirmed_within_lead_time_bucket",
    ]
    return merged[cols]


def run_violation_detection() -> None:
    """Execute violation checks, sensitivity diagnostics, and save reports."""
    if not CLEAN_DATA_PATH.exists():
        raise FileNotFoundError(f"Cleaned data file not found at: {CLEAN_DATA_PATH}")

    SUMMARY_MD_PATH.parent.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(
        CLEAN_DATA_PATH,
        parse_dates=["flight_date", "crawled_at", "dep_datetime"],
        dtype={"flight_Num": "Int64"},
    )
    df["lead_time_bucket"] = df["hours_to_flight"].apply(assign_lead_time_bucket)

    dep_time_conflicts = (
        df[df["flight_Num"].notna()]
        .groupby(["flight_date", "flight_Num", "origin", "dest", "Airline_Code"])["dep_time_str"]
        .nunique()
    )
    n_dep_conflicts = int((dep_time_conflicts > 1).sum())

    sensitivity_rows = []
    primary_check_a = None
    for win in SENSITIVITY_WINDOWS_MINUTES:
        res_w = detect_cross_agency_markup(df, window_minutes=win)
        n_comp = int((res_w["other_agency_count"] >= 1).sum())
        n_flag = int(res_w["flag_cross_agency_markup"].sum())
        sensitivity_rows.append(
            f"| `±{win} min` | {n_comp:,} | {n_flag:,} | {(n_flag / n_comp * 100) if n_comp else 0:.2f}% |"
        )
        if win == PRIMARY_WINDOW_MINUTES:
            primary_check_a = res_w

    check_b = detect_route_cabin_overpricing(df)

    enriched = pd.concat([df, primary_check_a, check_b], axis=1)
    enriched["flag_any_suspected_overpricing"] = (
        enriched["flag_cross_agency_markup"] | enriched["flag_route_cabin_overpricing"]
    )

    def assign_reason(row) -> str:
        if row["flag_cross_agency_markup"] and row["flag_route_cabin_overpricing"]:
            return "Both (Cross-Agency Markup + Route-Cabin Extreme Overpricing)"
        if row["flag_cross_agency_markup"]:
            return "Cross-Agency Same-Flight Markup"
        if row["flag_route_cabin_overpricing"]:
            return "Route-Cabin Extreme Peer Overpricing"
        return "None"

    enriched["violation_reason"] = enriched.apply(assign_reason, axis=1)

    flagged = enriched[enriched["flag_any_suspected_overpricing"]].copy()
    flagged.to_csv(SAMPLES_CSV_PATH, index=False, encoding="utf-8")

    total_rows = len(enriched)
    n_comp_primary = int((enriched["other_agency_count"] >= 1).sum())
    n_rule_a = int(enriched["flag_cross_agency_markup"].sum())
    n_rule_b = int(enriched["flag_route_cabin_overpricing"].sum())
    n_rule_b_confirmed = int(enriched["confirmed_within_lead_time_bucket"].sum())
    n_both = int((enriched["flag_cross_agency_markup"] & enriched["flag_route_cabin_overpricing"]).sum())
    n_total_flagged = len(flagged)

    lines = [
        "# Violation Detection Summary (Part 2: Suspected Overpricing & Cross-Agency Markup)",
        "",
        "## 1. Data Integrity & Diagnostic Checks",
        f"- **Total Records Analyzed:** `{total_rows:,}`",
        f"- **Flight Groups with >1 `dep_time_str` (controlled via `dep_time_str` in key):** `{n_dep_conflicts:,}`",
        "",
        "## 2. Overall Detection Counts (Primary Check A Window: ±60 min, Exact Departure Time)",
        f"- **Comparable Cross-Agency Offers (Competing Agency within ±60 min):** `{n_comp_primary:,}`",
        f"- **Check A Flagged (Cross-Agency Markup >= 20% & >= 10M):** `{n_rule_a:,}`",
        f"- **Check B Flagged (Route-Cabin Extreme Overpricing >= 2x Median & > Q3+3*IQR):** `{n_rule_b:,}`",
        f"  - *Confirmed even within same `lead_time_bucket` (`n >= 10`):* `{n_rule_b_confirmed:,}`",
        f"- **Flagged by Both Check A & Check B:** `{n_both:,}`",
        f"- **Total Unique Flagged Records:** `{n_total_flagged:,}` (`{n_total_flagged / total_rows * 100:.2f}%`)",
        "",
        "## 3. Check A Time-Window Sensitivity Analysis",
        "| Crawl Comparison Window | Comparable Offers | Flagged Markup Offers | Flagged Rate |",
        "| :--- | ---: | ---: | ---: |",
        *sensitivity_rows,
        "",
    ]

    lines.append("## 4. Agency Breakdown for Check A (±60 min Cross-Agency Comparison)")
    comp_df = enriched[enriched["other_agency_count"] >= 1]
    if len(comp_df) > 0:
        agency_stats = (
            comp_df.groupby("Agancy")
            .agg(
                comparable_offers=("id", "count"),
                flagged_markup_offers=("flag_cross_agency_markup", "sum"),
                mean_markup_pct=("markup_pct_vs_other_min", "mean"),
                median_markup_pct=("markup_pct_vs_other_min", "median"),
                max_markup_pct=("markup_pct_vs_other_min", "max"),
            )
            .reset_index()
        )
        agency_stats["flagged_rate_pct"] = (
            agency_stats["flagged_markup_offers"] / agency_stats["comparable_offers"] * 100.0
        ).round(2)
        lines.append("```text")
        lines.append(agency_stats.round(2).to_string(index=False))
        lines.append("```")
    else:
        lines.append("No cross-agency comparable offers found within ±60 minutes.")
    lines.append("")

    lines.append("## 5. Top 10 Sample Cases — Check A (Cross-Agency Same-Flight Markup)")
    top_a = (
        enriched[enriched["flag_cross_agency_markup"]]
        .sort_values("markup_pct_vs_other_min", ascending=False)
        .head(10)
    )
    if len(top_a) > 0:
        cols_a = [
            "id", "flight_date", "dep_time_str", "flight_Num", "route", "cabin", "Airline_Code",
            "Agancy", "price", "other_min_agency", "other_min_price",
            "markup_pct_vs_other_min", "other_time_diff_min", "aircraft",
        ]
        lines.append("```text")
        lines.append(top_a[cols_a].to_string(index=False))
        lines.append("```")
    else:
        lines.append("No cases triggered Check A within ±60 minutes.")
    lines.append("")

    lines.append("## 6. Top 10 Sample Cases — Check B (Route-Cabin Extreme Peer Overpricing)")
    top_b = (
        enriched[enriched["flag_route_cabin_overpricing"]]
        .sort_values(
            ["confirmed_within_lead_time_bucket", "ratio_to_segment_median"],
            ascending=[False, False],
        )
        .head(10)
    )
    if len(top_b) > 0:
        cols_b = [
            "id", "flight_date", "dep_time_str", "flight_Num", "route", "cabin", "Airline_Code",
            "Agancy", "price", "segment_median", "ratio_to_segment_median",
            "lead_time_bucket", "confirmed_within_lead_time_bucket", "aircraft",
        ]
        lines.append("```text")
        lines.append(top_b[cols_b].to_string(index=False))
        lines.append("```")
    else:
        lines.append("No cases triggered Check B.")
    lines.append("")

    lines.append("## 7. Top 10 Routes by Check B Flagged Count")
    if len(top_b) > 0:
        route_counts = (
            enriched[enriched["flag_route_cabin_overpricing"]]
            .groupby(["route", "cabin"])
            .agg(
                flagged_count=("id", "count"),
                confirmed_lead_time_count=("confirmed_within_lead_time_bucket", "sum"),
                max_price=("price", "max"),
                segment_median=("segment_median", "first"),
            )
            .sort_values("flagged_count", ascending=False)
            .head(10)
            .reset_index()
        )
        lines.append("```text")
        lines.append(route_counts.to_string(index=False))
        lines.append("```")
    else:
        lines.append("No routes flagged.")
    lines.append("")

    SUMMARY_MD_PATH.write_text("\n".join(lines), encoding="utf-8")

    print("High-precision violation detection completed!")
    print(f"Summary report saved to: {SUMMARY_MD_PATH}")
    print(f"Flagged samples CSV saved to: {SAMPLES_CSV_PATH}")
    print(f"Total flagged records: {n_total_flagged:,} / {total_rows:,}")


if __name__ == "__main__":
    run_violation_detection()