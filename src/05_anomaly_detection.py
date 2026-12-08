"""
Step 8 (Part 5): Anomaly & Unusual Behavior Detection Using Isolation Forest.
Trains an unsupervised Isolation Forest model on 6 scale-invariant contextual
pricing and timing features scaled via StandardScaler (with a 5% minimum scale
floor on route-cabin dispersion to prevent near-zero MAD blowups).

Generates:
  - 4 high-resolution PNG visualizations in outputs/figures/
  - outputs/tables/anomaly_detection_summary.md
  - outputs/tables/detected_anomalies.csv
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for clean file export
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


# -----------------------------------------------------------------------------
# Paths & Configuration
# -----------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "tickets_cleaned.csv"
PART2_SAMPLES_PATH = PROJECT_ROOT / "outputs" / "tables" / "suspected_violations_samples.csv"
FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"
SUMMARY_MD_PATH = PROJECT_ROOT / "outputs" / "tables" / "anomaly_detection_summary.md"
ANOMALIES_CSV_PATH = PROJECT_ROOT / "outputs" / "tables" / "detected_anomalies.csv"

sns.set_theme(style="whitegrid", context="notebook")

CONTAMINATION_RATE = 0.01  # Flag top 1.0% most anomalous records (~228 offers)
RANDOM_STATE = 42

MODEL_FEATURES = [
    "log_ratio_route_cabin",
    "robust_z_route_cabin",
    "log_ratio_airline_cabin",
    "log_ratio_route_leadtime",
    "log_same_flight_ratio",
    "hours_to_flight",
]


def assign_lead_bucket(hours: float) -> str:
    """Bucket hours_to_flight into lead-time intervals for contextual pricing baseline."""
    if pd.isna(hours):
        return "Unknown"
    if hours < 0:
        return "Negative (<0h)"
    if hours <= 6:
        return "0-6h"
    if hours <= 24:
        return "6-24h"
    if hours <= 72:
        return "1-3d"
    return ">3d"


def compute_robust_z_by_group(df: pd.DataFrame) -> tuple[pd.Series, pd.Series, pd.Series]:
    """
    Compute (route, cabin) segment count, median, and robust Z-score using MAD
    with IQR fallback and a strict minimum scale floor (5% of segment median)
    to prevent blowups on fixed-tariff routes.
    """
    seg_counts = df.groupby(["route", "cabin"])["price"].transform("count")
    seg_medians = df.groupby(["route", "cabin"])["price"].transform("median")

    abs_dev = (df["price"] - seg_medians).abs()
    mad = abs_dev.groupby([df["route"], df["cabin"]]).transform("median")
    mad_scale = 1.4826 * mad

    q75 = df.groupby(["route", "cabin"])["price"].transform(lambda s: s.quantile(0.75))
    q25 = df.groupby(["route", "cabin"])["price"].transform(lambda s: s.quantile(0.25))
    iqr_scale = (q75 - q25) / 1.349

    min_scale = np.maximum(0.05 * seg_medians, 1.0)
    raw_scale = np.where(mad_scale > 0, mad_scale, np.where(iqr_scale > 0, iqr_scale, min_scale))
    scale = np.maximum(raw_scale, min_scale)

    robust_z = (df["price"] - seg_medians) / scale
    return seg_counts, seg_medians, robust_z


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Build 6 contextual pricing & timing features without altering raw records."""
    feat_df = df.copy()
    feat_df["price_m"] = feat_df["price"] / 1_000_000.0
    feat_df["lead_bucket"] = feat_df["hours_to_flight"].apply(assign_lead_bucket)

    # 1 & 2. Route-Cabin relative ratio and floored robust Z-score
    seg_count, seg_median, robust_z = compute_robust_z_by_group(feat_df)
    feat_df["route_cabin_count"] = seg_count
    feat_df["route_cabin_median"] = seg_median
    feat_df["ratio_route_cabin"] = feat_df["price"] / seg_median
    feat_df["log_ratio_route_cabin"] = np.log(feat_df["ratio_route_cabin"])
    feat_df["robust_z_route_cabin"] = robust_z

    # 3. Airline-Cabin relative ratio
    airline_med = feat_df.groupby(["Airline_Code", "cabin"])["price"].transform("median")
    feat_df["ratio_airline_cabin"] = feat_df["price"] / airline_med
    feat_df["log_ratio_airline_cabin"] = np.log(feat_df["ratio_airline_cabin"])

    # 4. Route-Cabin-LeadTime relative ratio
    lead_med = feat_df.groupby(["route", "cabin", "lead_bucket"])["price"].transform("median")
    feat_df["ratio_route_leadtime"] = feat_df["price"] / lead_med
    feat_df["log_ratio_route_leadtime"] = np.log(feat_df["ratio_route_leadtime"])

    # 5. Same-flight minimum price ratio (for valid flight_Num records)
    feat_df["log_same_flight_ratio"] = 0.0
    valid_fn_mask = feat_df["flight_Num"].notna()
    flight_cols = ["flight_date", "dep_time_str", "flight_Num", "route", "Airline_Code", "cabin"]
    same_flight_min = feat_df.loc[valid_fn_mask].groupby(flight_cols)["price"].transform("min")
    feat_df.loc[valid_fn_mask, "log_same_flight_ratio"] = np.log(
        feat_df.loc[valid_fn_mask, "price"] / same_flight_min
    )

    return feat_df


def classify_anomaly_type(row: pd.Series) -> str:
    """Assign an interpretable behavioral category to each flagged record."""
    if row["hours_to_flight"] < 0:
        return "Negative Lead-Time + Price Anomaly"
    if row["ratio_route_cabin"] >= 1.80 or row["robust_z_route_cabin"] >= 5.0:
        return "Extreme High-Price Spike"
    if row["ratio_route_cabin"] <= 0.60 or row["robust_z_route_cabin"] <= -3.5:
        return "Abnormal Low-Price / Underpricing"
    return "Multivariate Airline / Peer Divergence"


def explain_top_drivers(scaled_row: np.ndarray) -> str:
    """Summarize the top 2 standardized feature deviations driving the anomaly."""
    pairs = sorted(
        zip(MODEL_FEATURES, scaled_row),
        key=lambda item: abs(item[1]),
        reverse=True,
    )
    top2 = [f"{name} ({val:+.1f} SD)" for name, val in pairs[:2]]
    return "; ".join(top2)


def plot_fig1_score_distribution(df: pd.DataFrame, threshold: float) -> None:
    """Figure 1: Isolation Forest decision score distribution & anomaly category breakdown."""
    fig, axes = plt.subplots(1, 2, figsize=(15.5, 5.6))

    normal_scores = df.loc[~df["is_anomaly"], "anomaly_score"]
    anom_scores = df.loc[df["is_anomaly"], "anomaly_score"]
    cutoff_disp = 0.0 if abs(threshold) < 1e-4 else threshold

    # Anchor bin edges cleanly at threshold so red and blue bars never mix in one bin
    s_min = float(df["anomaly_score"].min())
    s_max = float(df["anomaly_score"].max())
    left_bins = np.linspace(s_min, threshold, 18)
    right_bins = np.linspace(threshold, s_max, 45)

    axes[0].hist(
        normal_scores,
        bins=right_bins,
        color="#1f77b4",
        alpha=0.80,
        edgecolor="white",
        linewidth=0.4,
        label=f"Normal (n={len(normal_scores):,})",
    )
    axes[0].hist(
        anom_scores,
        bins=left_bins,
        color="#d62728",
        alpha=0.90,
        edgecolor="white",
        linewidth=0.4,
        label=f"Flagged Anomaly (n={len(anom_scores):,})",
    )
    axes[0].axvline(threshold, color="black", linestyle="--", linewidth=1.6, label=f"Cutoff = {cutoff_disp:.4f}")
    axes[0].set_title("A. Isolation Forest Anomaly Score Distribution", fontweight="bold")
    axes[0].set_xlabel("Decision Function Score (Lower = More Anomalous)")
    axes[0].set_ylabel("Number of Offers")
    axes[0].legend(loc="upper left", fontsize=9)

    anom_df = df[df["is_anomaly"]]
    cat_counts = anom_df["anomaly_category"].value_counts().sort_values(ascending=True)
    color_map = {
        "Extreme High-Price Spike": "#d62728",
        "Abnormal Low-Price / Underpricing": "#1f77b4",
        "Multivariate Airline / Peer Divergence": "#ff7f0e",
        "Negative Lead-Time + Price Anomaly": "#9467bd",
    }
    bar_colors = [color_map.get(c, "#7f7f7f") for c in cat_counts.index]
    bars = axes[1].barh(cat_counts.index, cat_counts.values, color=bar_colors, edgecolor="black", alpha=0.88)
    max_val = max(int(cat_counts.max()), 1)
    for bar, cnt in zip(bars, cat_counts.values):
        pct = cnt / len(anom_df) * 100.0
        axes[1].text(
            bar.get_width() + max_val * 0.02,
            bar.get_y() + bar.get_height() / 2.0,
            f"{cnt:,} ({pct:.1f}%)",
            va="center",
            fontsize=9.5,
            fontweight="bold",
        )
    axes[1].set_xlim(0, max_val * 1.28)
    axes[1].set_title("B. Breakdown of Flagged Anomalies by Behavior Type", fontweight="bold")
    axes[1].set_xlabel("Number of Flagged Offers")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "part5_fig1_anomaly_score_distribution.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_fig2_multivariate_scatter(df: pd.DataFrame) -> None:
    """Figure 2: Multivariate separation of normal vs. anomalous offers with clean shared legend."""
    fig, axes = plt.subplots(1, 2, figsize=(15.5, 6.2))
    normal = df[~df["is_anomaly"]]
    anom = df[df["is_anomaly"]]

    cat_palette = {
        "Extreme High-Price Spike": "#d62728",
        "Abnormal Low-Price / Underpricing": "#1f77b4",
        "Multivariate Airline / Peer Divergence": "#ff7f0e",
        "Negative Lead-Time + Price Anomaly": "#9467bd",
    }

    # Panel A
    axes[0].scatter(
        normal["hours_to_flight"],
        normal["log_ratio_route_cabin"],
        s=12,
        alpha=0.22,
        color="#7f7f7f",
        label=f"Normal Offers ({len(normal):,})",
    )
    for cat, color in cat_palette.items():
        sub = anom[anom["anomaly_category"] == cat]
        if not sub.empty:
            axes[0].scatter(
                sub["hours_to_flight"],
                sub["log_ratio_route_cabin"],
                s=40,
                alpha=0.92,
                color=color,
                edgecolor="black",
                linewidth=0.4,
                label=f"{cat} ({len(sub)})",
            )
    axes[0].axhline(0.0, color="black", linestyle="--", linewidth=1.0)
    axes[0].axvline(0.0, color="#9467bd", linestyle=":", linewidth=1.3)
    y0_min = float(df["log_ratio_route_cabin"].min())
    y0_max = float(df["log_ratio_route_cabin"].max())
    axes[0].set_ylim(y0_min - 0.15, y0_max + 0.18)
    axes[0].set_title("A. Lead Time vs. Route-Cabin Log Price Ratio", fontweight="bold")
    axes[0].set_xlabel("Hours Until Departure (<0 = Negative Lead Time)")
    axes[0].set_ylabel("ln(Price / Route-Cabin Median)")

    # Panel B
    axes[1].scatter(
        normal["log_ratio_airline_cabin"],
        normal["log_same_flight_ratio"],
        s=12,
        alpha=0.22,
        color="#7f7f7f",
    )
    for cat, color in cat_palette.items():
        sub = anom[anom["anomaly_category"] == cat]
        if not sub.empty:
            axes[1].scatter(
                sub["log_ratio_airline_cabin"],
                sub["log_same_flight_ratio"],
                s=40,
                alpha=0.92,
                color=color,
                edgecolor="black",
                linewidth=0.4,
            )
    axes[1].axvline(0.0, color="black", linestyle="--", linewidth=1.0)
    y1_max = float(df["log_same_flight_ratio"].max())
    axes[1].set_ylim(-0.08, y1_max + 0.12)
    axes[1].set_title("B. Airline Price Deviation vs. Same-Flight Peer Spread", fontweight="bold")
    axes[1].set_xlabel("ln(Price / Airline-Cabin Median)")
    axes[1].set_ylabel("ln(Price / Same-Flight Min Price)")

    # Place one shared legend cleanly above both panels so no data points are covered
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 1.04),
        ncol=3,
        fontsize=9,
        frameon=True,
    )

    plt.tight_layout(rect=[0, 0, 1, 0.93])
    plt.savefig(FIGURES_DIR / "part5_fig2_multivariate_anomaly_scatter.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_fig3_agency_and_routes(df: pd.DataFrame) -> None:
    """Figure 3: Anomaly rate by ticket-selling website (Agancy) and Top 10 anomalous routes."""
    fig, axes = plt.subplots(1, 2, figsize=(15.5, 5.8))

    ag_stats = (
        df.groupby("Agancy", as_index=False)
        .agg(total=("id", "count"), anomalies=("is_anomaly", "sum"))
    )
    ag_stats["anomaly_rate_pct"] = (ag_stats["anomalies"] / ag_stats["total"] * 100.0).round(2)
    ag_stats = ag_stats.sort_values("anomaly_rate_pct", ascending=False)

    bars_a = axes[0].bar(ag_stats["Agancy"], ag_stats["anomaly_rate_pct"], color="#ff7f0e", edgecolor="black", alpha=0.88)
    max_rate = max(float(ag_stats["anomaly_rate_pct"].max()), 1.0)
    for bar, (_, r) in zip(bars_a, ag_stats.iterrows()):
        axes[0].text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + max_rate * 0.02,
            f"{r['anomaly_rate_pct']:.2f}%\n({int(r['anomalies'])}/{int(r['total']):,})",
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
        )
    axes[0].set_ylim(0, max_rate * 1.25)
    axes[0].set_title("A. ML Anomaly Rate by Ticket-Selling Website (Agancy)", fontweight="bold")
    axes[0].set_xlabel("Agency Code")
    axes[0].set_ylabel("Anomaly Rate (%)")

    route_top = (
        df[df["is_anomaly"]]
        .groupby("route", as_index=False)
        .agg(anomalies=("id", "count"))
        .sort_values("anomalies", ascending=False)
        .head(10)
        .sort_values("anomalies", ascending=True)
    )
    bars_b = axes[1].barh(route_top["route"], route_top["anomalies"], color="#d62728", edgecolor="black", alpha=0.85)
    max_r = max(int(route_top["anomalies"].max()), 1) if not route_top.empty else 1
    for bar, cnt in zip(bars_b, route_top["anomalies"].values):
        axes[1].text(
            bar.get_width() + max_r * 0.02,
            bar.get_y() + bar.get_height() / 2.0,
            f"{int(cnt)}",
            va="center",
            fontsize=9,
            fontweight="bold",
        )
    axes[1].set_xlim(0, max_r * 1.18)
    axes[1].xaxis.set_major_locator(MaxNLocator(integer=True))
    axes[1].set_title("B. Top 10 Routes by Flagged Anomaly Count", fontweight="bold")
    axes[1].set_xlabel("Number of Flagged Anomalies")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "part5_fig3_anomalies_by_agency_and_routes.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_fig4_validation_and_drivers(df: pd.DataFrame, scaled_features: np.ndarray) -> None:
    """Figure 4: Standardized feature separation (SD units) & overlap with Part 2 rules."""
    fig, axes = plt.subplots(1, 2, figsize=(15.5, 5.8))

    abs_df = pd.DataFrame(np.abs(scaled_features), columns=MODEL_FEATURES, index=df.index)
    abs_df["group"] = np.where(df["is_anomaly"], "Flagged Anomaly", "Normal Offer")
    melted = abs_df.melt(id_vars="group", var_name="feature", value_name="abs_scaled_val")
    summary_feat = (
        melted.groupby(["feature", "group"], as_index=False)["abs_scaled_val"]
        .mean()
    )
    feature_order = (
        summary_feat[summary_feat["group"] == "Flagged Anomaly"]
        .sort_values("abs_scaled_val", ascending=False)["feature"]
        .tolist()
    )

    sns.barplot(
        data=summary_feat,
        y="feature",
        x="abs_scaled_val",
        hue="group",
        order=feature_order,
        palette={"Normal Offer": "#aec7e8", "Flagged Anomaly": "#d62728"},
        ax=axes[0],
    )
    axes[0].set_title("A. Feature Separation: Mean |Standardized Deviation|", fontweight="bold")
    axes[0].set_xlabel("Mean Absolute Deviation (Standard Deviation Units)")
    axes[0].set_ylabel("Engineered Feature")
    axes[0].legend(loc="lower right", fontsize=9)

    if PART2_SAMPLES_PATH.exists():
        part2_df = pd.read_csv(PART2_SAMPLES_PATH)
        part2_ids = set(part2_df["id"].tolist())
    else:
        part2_ids = set()

    df_p2 = df["id"].isin(part2_ids)
    both_cnt = int((df["is_anomaly"] & df_p2).sum())
    ml_only_cnt = int((df["is_anomaly"] & ~df_p2).sum())
    rule_only_cnt = int((~df["is_anomaly"] & df_p2).sum())

    labels = [
        "Detected by Both\n(ML + Part 2 Rules)",
        "ML Only\n(Low-Price / Multivariate)",
        "Part 2 Rules Only\n(Agency Markup / Fence)",
    ]
    vals = [both_cnt, ml_only_cnt, rule_only_cnt]
    colors = ["#9467bd", "#d62728", "#1f77b4"]
    bars = axes[1].bar(labels, vals, color=colors, edgecolor="black", alpha=0.88)
    max_v = max(vals) if max(vals) > 0 else 1
    for bar, v in zip(bars, vals):
        axes[1].text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + max_v * 0.02,
            f"{v:,}",
            ha="center",
            va="bottom",
            fontsize=10.5,
            fontweight="bold",
        )
    axes[1].set_ylim(0, max_v * 1.18)
    axes[1].set_title("B. Validation Overlap: Isolation Forest vs. Part 2 Rule Engine", fontweight="bold")
    axes[1].set_ylabel("Number of Flagged Records")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "part5_fig4_feature_drivers_and_overlap.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def run_anomaly_detection() -> None:
    """Execute Part 5 Isolation Forest pipeline, generate visuals, and export summary."""
    if not CLEAN_DATA_PATH.exists():
        raise FileNotFoundError(f"Cleaned dataset not found at: {CLEAN_DATA_PATH}")

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    SUMMARY_MD_PATH.parent.mkdir(parents=True, exist_ok=True)

    raw_df = pd.read_csv(
        CLEAN_DATA_PATH,
        parse_dates=["flight_date", "crawled_at", "dep_datetime"],
        dtype={"flight_Num": "Int64"},
    )

    df = engineer_features(raw_df)

    # Scale features cleanly using StandardScaler and fit Isolation Forest
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(df[MODEL_FEATURES].to_numpy())

    model = IsolationForest(
        n_estimators=300,
        contamination=CONTAMINATION_RATE,
        max_samples="auto",
        random_state=RANDOM_STATE,
        n_jobs=-1,
    )
    preds = model.fit_predict(X_scaled)
    scores = model.decision_function(X_scaled)

    df["anomaly_score"] = scores
    df["is_anomaly"] = preds == -1
    cutoff_threshold = float(df.loc[df["is_anomaly"], "anomaly_score"].max())

    df["anomaly_category"] = "Normal"
    anom_indices = df.index[df["is_anomaly"]]
    for idx in anom_indices:
        df.at[idx, "anomaly_category"] = classify_anomaly_type(df.loc[idx])

    df["top_feature_drivers"] = [
        explain_top_drivers(X_scaled[i]) if df["is_anomaly"].iloc[i] else ""
        for i in range(len(df))
    ]

    anomalies_df = df[df["is_anomaly"]].sort_values("anomaly_score", ascending=True).copy()
    anomalies_df.to_csv(ANOMALIES_CSV_PATH, index=False, encoding="utf-8")

    # Generate 4 polished figures
    plot_fig1_score_distribution(df, cutoff_threshold)
    plot_fig2_multivariate_scatter(df)
    plot_fig3_agency_and_routes(df)
    plot_fig4_validation_and_drivers(df, X_scaled)

    n_total = len(df)
    n_anom = len(anomalies_df)
    n_high_support = int((anomalies_df["route_cabin_count"] >= 10).sum())
    n_low_support = int((anomalies_df["route_cabin_count"] < 5).sum())

    if PART2_SAMPLES_PATH.exists():
        part2_ids = set(pd.read_csv(PART2_SAMPLES_PATH)["id"].tolist())
        n_overlap_p2 = int(anomalies_df["id"].isin(part2_ids).sum())
    else:
        part2_ids = set()
        n_overlap_p2 = 0

    cat_summary = (
        anomalies_df["anomaly_category"]
        .value_counts()
        .to_frame("count")
        .assign(pct=lambda d: (d["count"] / n_anom * 100.0).round(2))
    )

    cabin_summary = (
        df.groupby("cabin", as_index=False)
        .agg(total=("id", "count"), anomalies=("is_anomaly", "sum"))
        .assign(anomaly_rate_pct=lambda d: (d["anomalies"] / d["total"] * 100.0).round(2))
    )

    agency_summary = (
        df.groupby("Agancy", as_index=False)
        .agg(total=("id", "count"), anomalies=("is_anomaly", "sum"))
        .assign(anomaly_rate_pct=lambda d: (d["anomalies"] / d["total"] * 100.0).round(2))
        .sort_values("anomaly_rate_pct", ascending=False)
    )

    sample_cols = [
        "id", "flight_date", "flight_Num", "route", "cabin", "Airline_Code", "Agancy",
        "price_m", "route_cabin_median", "ratio_route_cabin", "hours_to_flight",
        "route_cabin_count", "anomaly_score", "anomaly_category", "top_feature_drivers",
    ]
    top15 = anomalies_df[sample_cols].head(15).copy()
    top15["route_cabin_median_m"] = (top15["route_cabin_median"] / 1_000_000.0).round(1)
    top15["price_m"] = top15["price_m"].round(1)
    top15["ratio_route_cabin"] = top15["ratio_route_cabin"].round(2)
    top15["hours_to_flight"] = top15["hours_to_flight"].round(1)
    top15["anomaly_score"] = top15["anomaly_score"].round(4)

    display_cols = [
        "id", "route", "cabin", "Airline_Code", "Agancy", "price_m",
        "route_cabin_median_m", "ratio_route_cabin", "hours_to_flight",
        "route_cabin_count", "anomaly_score", "anomaly_category", "top_feature_drivers",
    ]

    high_support_samples = anomalies_df[anomalies_df["route_cabin_count"] >= 10][sample_cols].head(10).copy()
    high_support_samples["route_cabin_median_m"] = (high_support_samples["route_cabin_median"] / 1_000_000.0).round(1)
    high_support_samples["price_m"] = high_support_samples["price_m"].round(1)
    high_support_samples["ratio_route_cabin"] = high_support_samples["ratio_route_cabin"].round(2)
    high_support_samples["hours_to_flight"] = high_support_samples["hours_to_flight"].round(1)
    high_support_samples["anomaly_score"] = high_support_samples["anomaly_score"].round(4)

    cutoff_disp = 0.0 if abs(cutoff_threshold) < 1e-4 else cutoff_threshold

    lines = [
        "# Anomaly Detection Summary (Part 5: Isolation Forest)",
        "",
        "## 1. Model Configuration & Overall Counts",
        f"- **Algorithm:** `IsolationForest(n_estimators=300, contamination={CONTAMINATION_RATE}, random_state={RANDOM_STATE})` + `StandardScaler`",
        f"- **Input Features (`6`):** `{MODEL_FEATURES}`",
        f"- **Total Records Evaluated:** `{n_total:,}`",
        f"- **Flagged Anomalies:** `{n_anom:,}` (`{n_anom / n_total * 100:.2f}%`)",
        f"- **Decision Score Cutoff:** `{cutoff_disp:.4f}`",
        "",
        "## 2. Anomaly Behavior Categories",
        "```text",
        cat_summary.to_string(),
        "```",
        "",
        "## 3. Initial Validity Checks",
        f"- **High Peer Support (`route_cabin_count >= 10`):** `{n_high_support:,}` / `{n_anom:,}` (`{n_high_support / n_anom * 100:.1f}%`)",
        f"- **Sparse Segment Support (`route_cabin_count < 5`):** `{n_low_support:,}` / `{n_anom:,}` (`{n_low_support / n_anom * 100:.1f}%`)",
        f"- **Overlap with Part 2 Rule-Based Flags (`{len(part2_ids):,}` records):** `{n_overlap_p2:,}` flagged by both ML and Part 2 rules (`{n_anom - n_overlap_p2:,}` newly uncovered by ML)",
        "",
        "## 4. Breakdown by Cabin Class & Agency",
        "```text",
        cabin_summary.to_string(index=False),
        "```",
        "```text",
        agency_summary.to_string(index=False),
        "```",
        "",
        "## 5. Top 15 Most Severe Anomalies (All Segments)",
        "```text",
        top15[display_cols].to_string(index=False),
        "```",
        "",
        "## 6. Top 10 High-Support Anomalies (`route_cabin_count >= 10`)",
        "```text",
        high_support_samples[display_cols].to_string(index=False),
        "```",
        "",
    ]

    SUMMARY_MD_PATH.write_text("\n".join(lines), encoding="utf-8")

    print("Part 5 anomaly detection completed successfully!")
    print(f"4 charts saved in: {FIGURES_DIR}")
    print(f"Summary report saved to: {SUMMARY_MD_PATH}")
    print(f"Detected anomalies CSV saved to: {ANOMALIES_CSV_PATH}")
    print(f"Total flagged anomalies: {n_anom:,} / {n_total:,}")


if __name__ == "__main__":
    run_anomaly_detection()