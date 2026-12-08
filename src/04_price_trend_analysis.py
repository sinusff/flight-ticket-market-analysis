"""
Step 7 (Part 4): Ticket Price Trend Analysis Approaching Departure.
Analyzes how ticket prices evolve as departure approaches (hours_to_flight -> 0)
at two levels:
  1. Market-wide level (raw prices, route-cabin normalized price index, and
     same-flight multi-snapshot repricing trajectories across 5,414 flights).
  2. Three selected high-coverage routes across distinct route archetypes.

Generates 5 high-resolution PNG visualizations in outputs/figures/ and
exports a verifiable statistical summary to outputs/tables/price_trend_summary.md.
"""

from pathlib import Path
import matplotlib
matplotlib.use("Agg")  # Use non-interactive backend for clean file saving
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd
import seaborn as sns


# -----------------------------------------------------------------------------
# Paths & Visual Theme
# -----------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLEAN_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "tickets_cleaned.csv"
FIGURES_DIR = PROJECT_ROOT / "outputs" / "figures"
SUMMARY_MD_PATH = PROJECT_ROOT / "outputs" / "tables" / "price_trend_summary.md"

sns.set_theme(style="whitegrid", context="notebook")

# Ordered lead-time buckets matching actual data range (0 to 189 hours / 7.9 days)
BUCKET_ORDER = [
    ">7d",
    "5-7d",
    "3-5d",
    "2-3d",
    "1-2d",
    "12-24h",
    "6-12h",
    "0-6h",
]

BUCKET_HOURS_EDGES = [0, 6, 12, 24, 48, 72, 120, 168, np.inf]
BUCKET_LABELS_ASC = ["0-6h", "6-12h", "12-24h", "1-2d", "2-3d", "3-5d", "5-7d", ">7d"]


def load_and_prepare() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load cleaned data and isolate valid pre-departure listings (hours_to_flight >= 0)."""
    if not CLEAN_DATA_PATH.exists():
        raise FileNotFoundError(f"Cleaned dataset not found at: {CLEAN_DATA_PATH}")

    df = pd.read_csv(
        CLEAN_DATA_PATH,
        parse_dates=["flight_date", "crawled_at", "dep_datetime"],
        dtype={"flight_Num": "Int64"},
    )
    df["price_m"] = df["price"] / 1_000_000.0

    # Keep only valid pre-departure offers for lead-time trend modeling
    valid = df[df["hours_to_flight"] >= 0].copy()

    valid["lead_bucket"] = pd.cut(
        valid["hours_to_flight"],
        bins=BUCKET_HOURS_EDGES,
        labels=BUCKET_LABELS_ASC,
        include_lowest=True,
        right=True,
    )
    valid["lead_bucket"] = pd.Categorical(
        valid["lead_bucket"], categories=BUCKET_ORDER, ordered=True
    )

    # Compute route-cabin normalized price index to eliminate route-mix composition bias
    seg_medians = valid.groupby(["route", "cabin"])["price"].transform("median")
    valid["norm_price_index"] = valid["price"] / seg_medians

    return df, valid


def select_three_routes(valid: pd.DataFrame) -> list[str]:
    """
    Objectively select 3 high-volume, well-covered Economy routes across distinct categories:
      1. Top Domestic Trunk corridor (e.g., MHD-THR / THR-MHD)
      2. Top Domestic Regional/Tourism corridor (non-MHD)
      3. Top International corridor
    """
    econ = valid[valid["cabin"] == "Economy"].copy()
    route_summary = (
        econ.groupby("route", as_index=False)
        .agg(
            offers=("id", "count"),
            buckets_covered=("lead_bucket", lambda s: s.value_counts().ge(5).sum()),
            median_price_m=("price_m", "median"),
        )
        .sort_values("offers", ascending=False)
    )

    well_covered = route_summary[route_summary["buckets_covered"] >= 5].copy()
    if len(well_covered) < 3:
        well_covered = route_summary.copy()

    intl_airports = {"IST", "IKA", "DXB", "NJF", "EVN", "DOH", "MCT", "FRA", "SVO", "VKO", "LED", "AYT", "ADB", "DUS"}
    mhd_trunk_routes = {"THR-MHD", "MHD-THR"}

    def has_intl(route_str: str) -> bool:
        parts = route_str.split("-")
        return any(p in intl_airports for p in parts)

    trunk_candidates = well_covered[well_covered["route"].isin(mhd_trunk_routes)]
    route_1 = trunk_candidates.iloc[0]["route"] if not trunk_candidates.empty else well_covered.iloc[0]["route"]

    intl_candidates = well_covered[well_covered["route"].apply(has_intl)]
    route_2 = intl_candidates.iloc[0]["route"] if not intl_candidates.empty else well_covered.iloc[1]["route"]

    secondary_candidates = well_covered[
        (~well_covered["route"].isin(mhd_trunk_routes))
        & (~well_covered["route"].apply(has_intl))
        & (~well_covered["route"].isin([route_1, route_2]))
    ]
    route_3 = secondary_candidates.iloc[0]["route"] if not secondary_candidates.empty else well_covered.iloc[2]["route"]

    return [route_1, route_3, route_2]


def compute_longitudinal_tracking(valid: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Track identical physical flights (flight_date, dep_time_str, flight_Num, route,
    Airline_Code, cabin) observed >= 2 times across crawls spanning >= 2 hours.
    Note: consecutive observations may originate from different portals (Agancy).
    """
    tracked_base = valid[valid["flight_Num"].notna()].copy()
    key_cols = ["flight_date", "dep_time_str", "flight_Num", "route", "Airline_Code", "cabin"]

    tracked_base = tracked_base.sort_values("crawled_at")
    grp_stats = (
        tracked_base.groupby(key_cols, as_index=False)["crawled_at"]
        .agg(
            obs_count="count",
            min_crawl="min",
            max_crawl="max",
        )
    )
    grp_stats["span_hours"] = (grp_stats["max_crawl"] - grp_stats["min_crawl"]).dt.total_seconds() / 3600.0
    eligible_keys = grp_stats[(grp_stats["obs_count"] >= 2) & (grp_stats["span_hours"] >= 2.0)][key_cols]

    tracked = tracked_base.merge(eligible_keys, on=key_cols, how="inner")
    tracked = tracked.sort_values(key_cols + ["crawled_at"]).reset_index(drop=True)

    tracked["first_price"] = tracked.groupby(key_cols)["price"].transform("first")
    tracked["last_price"] = tracked.groupby(key_cols)["price"].transform("last")
    tracked["pct_vs_first"] = (tracked["price"] - tracked["first_price"]) / tracked["first_price"] * 100.0
    tracked["obs_rank"] = tracked.groupby(key_cols).cumcount()

    flight_outcomes = (
        tracked.groupby(key_cols, as_index=False)
        .agg(
            first_price=("first_price", "first"),
            last_price=("last_price", "first"),
            obs_count=("id", "count"),
            agencies_seen=("Agancy", "nunique"),
            min_hours=("hours_to_flight", "min"),
            max_hours=("hours_to_flight", "max"),
        )
    )
    flight_outcomes["total_pct_change"] = (
        (flight_outcomes["last_price"] - flight_outcomes["first_price"])
        / flight_outcomes["first_price"]
        * 100.0
    )

    def label_direction(pct: float) -> str:
        if pct > 1.0:
            return "Increased (> +1%)"
        if pct < -1.0:
            return "Decreased (< -1%)"
        return "Stable (±1%)"

    flight_outcomes["direction"] = flight_outcomes["total_pct_change"].apply(label_direction)
    return tracked, flight_outcomes


def plot_fig1_market_curves(valid: pd.DataFrame) -> None:
    """Figure 1: Market-wide raw price & normalized price index across lead-time buckets."""
    fig, axes = plt.subplots(1, 2, figsize=(15.5, 6), sharex=True)
    x_all = np.arange(len(BUCKET_ORDER))

    # Panel A: Economy vs Business Raw Median & IQR (strictly aligned with BUCKET_ORDER)
    for cabin_name, color in [("Economy", "#1f77b4"), ("Business", "#ff7f0e")]:
        sub = valid[valid["cabin"] == cabin_name]
        agg = (
            sub.groupby("lead_bucket", observed=False)["price_m"]
            .agg(
                n="count",
                median="median",
                p25=lambda s: s.quantile(0.25),
                p75=lambda s: s.quantile(0.75),
            )
            .reindex(BUCKET_ORDER)
        )
        mask = agg["median"].notna().to_numpy()
        axes[0].plot(x_all[mask], agg.loc[mask, "median"], marker="o", linewidth=2.5, color=color, label=f"{cabin_name} Median")
        axes[0].fill_between(
            x_all[mask],
            agg.loc[mask, "p25"],
            agg.loc[mask, "p75"],
            color=color,
            alpha=0.18,
            label=f"{cabin_name} IQR (P25-P75)",
        )

    axes[0].set_xticks(x_all)
    axes[0].set_xticklabels(BUCKET_ORDER, rotation=20)
    axes[0].set_title("A. Market-Wide Ticket Price by Lead Time (Raw Millions)", fontweight="bold")
    axes[0].set_xlabel("Time Remaining Until Departure (Approaching Takeoff ->)")
    axes[0].set_ylabel("Ticket Price (Million Units)")
    axes[0].legend(loc="upper right", fontsize=9)

    # Panel B: Route-Cabin Normalized Price Index (controls route-mix bias)
    econ = valid[valid["cabin"] == "Economy"]
    norm_agg = (
        econ.groupby("lead_bucket", observed=False)["norm_price_index"]
        .agg(
            n="count",
            median="median",
            mean="mean",
            p25=lambda s: s.quantile(0.25),
            p75=lambda s: s.quantile(0.75),
            p90=lambda s: s.quantile(0.90),
        )
        .reindex(BUCKET_ORDER)
    )
    mask_b = norm_agg["median"].notna().to_numpy()
    axes[1].plot(x_all[mask_b], norm_agg.loc[mask_b, "median"], marker="o", linewidth=2.5, color="#1f77b4", label="Normalized Median (Index)")
    axes[1].plot(x_all[mask_b], norm_agg.loc[mask_b, "mean"], marker="s", linestyle="--", linewidth=2.0, color="#d62728", label="Normalized Mean (Index)")
    axes[1].plot(x_all[mask_b], norm_agg.loc[mask_b, "p90"], marker="^", linestyle=":", linewidth=1.8, color="#9467bd", label="Normalized P90 (Upper Tail)")
    axes[1].fill_between(
        x_all[mask_b],
        norm_agg.loc[mask_b, "p25"],
        norm_agg.loc[mask_b, "p75"],
        color="#1f77b4",
        alpha=0.15,
        label="IQR (P25-P75)",
    )
    axes[1].axhline(1.0, color="gray", linestyle="-.", linewidth=1.1, label="Route Baseline (1.00)")

    # Place sample-size labels cleanly along the bottom margin
    axes[1].set_ylim(0.70, 1.65)
    for idx, (_, row) in enumerate(norm_agg.iterrows()):
        if pd.notna(row["median"]):
            axes[1].text(
                idx,
                0.725,
                f"n={int(row['n']):,}",
                ha="center",
                va="bottom",
                fontsize=8,
                color="#444444",
            )

    axes[1].set_xticks(x_all)
    axes[1].set_xticklabels(BUCKET_ORDER, rotation=20)
    axes[1].set_title("B. Economy Route-Normalized Price Index (Controls Route Mix)", fontweight="bold")
    axes[1].set_xlabel("Time Remaining Until Departure (Approaching Takeoff ->)")
    axes[1].set_ylabel("Price / (Route-Cabin Median)")
    axes[1].legend(loc="upper left", fontsize=8.5)

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "part4_fig1_market_lead_time_raw_vs_normalized.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_fig2_longitudinal_trajectory(tracked: pd.DataFrame, flight_outcomes: pd.DataFrame) -> None:
    """Figure 2: Multi-snapshot same-flight repricing direction & drift over time."""
    fig, axes = plt.subplots(1, 2, figsize=(15.5, 5.8))

    # Panel A: Distribution of earliest-to-latest price direction across tracked flights
    order_dir = ["Increased (> +1%)", "Stable (±1%)", "Decreased (< -1%)"]
    counts = flight_outcomes["direction"].value_counts().reindex(order_dir, fill_value=0)
    total_cnt = int(counts.sum())
    shares = (counts / total_cnt * 100.0) if total_cnt > 0 else counts * 0.0
    colors = ["#d62728", "#2ca02c", "#1f77b4"]

    bars = axes[0].bar(order_dir, counts.values, color=colors, edgecolor="black", alpha=0.88)
    max_bar = max(int(counts.max()), 1)
    for bar, cnt, sh in zip(bars, counts.values, shares.values):
        axes[0].text(
            bar.get_x() + bar.get_width() / 2.0,
            bar.get_height() + max_bar * 0.02,
            f"{cnt:,}\n({sh:.1f}%)",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )
    axes[0].set_ylim(0, max_bar * 1.22)
    axes[0].set_title(
        f"A. Same-Flight Price Direction (n={total_cnt:,} Flights, Span ≥ 2h)",
        fontweight="bold",
    )
    axes[0].set_ylabel("Number of Tracked Flight-Cabin Units")

    # Panel B: Subsequent price drift relative to earliest snapshot across lead-time buckets
    subsequent = tracked[tracked["obs_rank"] >= 1].copy()
    x_all = np.arange(len(BUCKET_ORDER))
    drift = (
        subsequent.groupby("lead_bucket", observed=False)["pct_vs_first"]
        .agg(
            n="count",
            mean="mean",
            median="median",
            p75=lambda s: s.quantile(0.75),
            p25=lambda s: s.quantile(0.25),
        )
        .reindex(BUCKET_ORDER)
    )
    mask_d = drift["median"].notna().to_numpy()
    axes[1].plot(x_all[mask_d], drift.loc[mask_d, "mean"], marker="o", linewidth=2.5, color="#d62728", label="Mean % Change vs. Initial Price")
    axes[1].plot(x_all[mask_d], drift.loc[mask_d, "median"], marker="s", linewidth=2.2, color="#1f77b4", label="Median % Change vs. Initial Price")
    axes[1].fill_between(
        x_all[mask_d],
        drift.loc[mask_d, "p25"],
        drift.loc[mask_d, "p75"],
        color="#1f77b4",
        alpha=0.14,
        label="IQR (P25-P75)",
    )
    axes[1].axhline(0.0, color="gray", linestyle="--", linewidth=1.1)
    axes[1].yaxis.set_major_formatter(mtick.PercentFormatter())

    # Add clean bottom headroom for sample counts
    y_min = float(np.nanmin(drift["p25"])) if mask_d.any() else -10.0
    y_max = float(np.nanmax([drift["p75"].max(), drift["mean"].max()])) if mask_d.any() else 10.0
    y_span = max(y_max - y_min, 10.0)
    axes[1].set_ylim(y_min - y_span * 0.20, y_max + y_span * 0.25)

    for idx, (_, row) in enumerate(drift.iterrows()):
        if pd.notna(row["median"]):
            axes[1].text(
                idx,
                y_min - y_span * 0.16,
                f"n={int(row['n']):,}",
                ha="center",
                va="bottom",
                fontsize=8,
                color="#444444",
            )

    axes[1].set_xticks(x_all)
    axes[1].set_xticklabels(BUCKET_ORDER, rotation=20)
    axes[1].set_title("B. Within-Flight Price Drift Approaching Departure", fontweight="bold")
    axes[1].set_xlabel("Time Remaining Until Departure (Approaching Takeoff ->)")
    axes[1].set_ylabel("% Change Relative to Earliest Observed Price")
    axes[1].legend(loc="upper left", fontsize=8.5)

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "part4_fig2_within_flight_price_trajectory.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_fig3_three_routes(valid: pd.DataFrame, selected_routes: list[str]) -> None:
    """Figure 3: Detailed Economy lead-time trends across the 3 selected routes."""
    econ = valid[valid["cabin"] == "Economy"]
    fig, axes = plt.subplots(1, 3, figsize=(17.5, 5.8), sharex=True)
    x_all = np.arange(len(BUCKET_ORDER))

    palette = ["#1f77b4", "#2ca02c", "#d62728"]
    for idx, route in enumerate(selected_routes):
        ax = axes[idx]
        sub = econ[econ["route"] == route]
        agg = (
            sub.groupby("lead_bucket", observed=False)["price_m"]
            .agg(
                n="count",
                median="median",
                p25=lambda s: s.quantile(0.25),
                p75=lambda s: s.quantile(0.75),
                p90=lambda s: s.quantile(0.90),
            )
            .reindex(BUCKET_ORDER)
        )
        mask = agg["median"].notna().to_numpy()

        ax.plot(x_all[mask], agg.loc[mask, "median"], marker="o", linewidth=2.5, color=palette[idx], label="Median")
        ax.plot(x_all[mask], agg.loc[mask, "p90"], marker="^", linestyle=":", linewidth=1.8, color="#555555", label="P90")
        ax.fill_between(
            x_all[mask],
            agg.loc[mask, "p25"],
            agg.loc[mask, "p75"],
            color=palette[idx],
            alpha=0.18,
            label="IQR (P25-P75)",
        )

        # Give generous vertical padding so legend and sample counts never overlap curves
        y_low = float(agg.loc[mask, "p25"].min())
        y_high = float(agg.loc[mask, "p90"].max())
        y_span = max(y_high - y_low, 10.0)
        ax.set_ylim(y_low - y_span * 0.18, y_high + y_span * 0.28)

        for xi, (_, r) in enumerate(agg.iterrows()):
            if pd.notna(r["median"]):
                ax.text(
                    xi,
                    y_low - y_span * 0.14,
                    f"n={int(r['n'])}",
                    ha="center",
                    va="bottom",
                    fontsize=7.5,
                    color="#444444",
                )

        ax.set_xticks(x_all)
        ax.set_xticklabels(BUCKET_ORDER, rotation=25)
        ax.set_title(f"Route: {route} (Economy, n={len(sub):,})", fontweight="bold")
        ax.set_xlabel("Time to Departure ->")
        if idx == 0:
            ax.set_ylabel("Ticket Price (Million Units)")
        ax.legend(loc="upper left", ncol=3, fontsize=8, frameon=True)

    fig.suptitle("Lead-Time Pricing Patterns Across Three Selected Routes (Economy Class)", fontsize=13.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "part4_fig3_three_routes_comparison.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_fig4_route_heatmap(valid: pd.DataFrame) -> None:
    """Figure 4: Heatmap of Normalized Price Index across Top 12 Economy routes & lead-time buckets."""
    econ = valid[valid["cabin"] == "Economy"]
    top12_routes = econ["route"].value_counts().head(12).index.tolist()
    sub = econ[econ["route"].isin(top12_routes)]

    pivot = (
        sub.pivot_table(
            index="route",
            columns="lead_bucket",
            values="norm_price_index",
            aggfunc="median",
            observed=False,
        )
        .reindex(index=top12_routes, columns=BUCKET_ORDER)
    )

    fig, ax = plt.subplots(figsize=(13, 6.5))
    sns.heatmap(
        pivot,
        annot=True,
        fmt=".2f",
        cmap="RdYlGn_r",
        center=1.0,
        linewidths=0.5,
        cbar_kws={"label": "Normalized Price Index (1.00 = Route Median)"},
        ax=ax,
    )
    ax.set_title("Economy Normalized Price Index Across Top 12 Routes by Lead-Time Bucket", fontweight="bold", pad=12)
    ax.set_xlabel("Time Remaining Until Departure (Approaching Takeoff ->)")
    ax.set_ylabel("Flight Route (Top 12 by Offer Volume)")

    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "part4_fig4_heatmap_route_leadtime.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def plot_fig5_continuous_scatter_3routes(valid: pd.DataFrame, selected_routes: list[str]) -> None:
    """Figure 5: Continuous scatter + rolling median of hours_to_flight vs price for 3 selected routes."""
    sub_all = valid[valid["route"].isin(selected_routes)].copy()
    fig, axes = plt.subplots(1, 3, figsize=(17.5, 5.8), sharex=True)

    cabin_palette = {"Economy": "#1f77b4", "Business": "#ff7f0e", "PremiumEconomy": "#2ca02c"}

    for idx, route in enumerate(selected_routes):
        ax = axes[idx]
        sub = sub_all[sub_all["route"] == route].copy()

        for cabin_name in ["Economy", "Business", "PremiumEconomy"]:
            csub = sub[sub["cabin"] == cabin_name]
            if csub.empty:
                continue
            ax.scatter(
                csub["hours_to_flight"],
                csub["price_m"],
                alpha=0.38,
                s=18,
                color=cabin_palette[cabin_name],
                label=f"{cabin_name} (n={len(csub):,})",
            )

        econ_sub = sub[sub["cabin"] == "Economy"].sort_values("hours_to_flight")
        if len(econ_sub) >= 20:
            win = max(15, len(econ_sub) // 12)
            roll_med = econ_sub["price_m"].rolling(window=win, center=True, min_periods=5).median()
            ax.plot(econ_sub["hours_to_flight"], roll_med, color="#111111", linewidth=2.2, label="Economy Rolling Median")

        y_min = float(sub["price_m"].min())
        y_max = float(sub["price_m"].max())
        ax.set_ylim(max(0, y_min - (y_max - y_min) * 0.05), y_max + (y_max - y_min) * 0.18)

        ax.invert_xaxis()
        ax.set_title(f"{route} — Continuous Price vs. Hours to Flight", fontweight="bold")
        ax.set_xlabel("Hours Until Departure (Approaching 0h ->)")
        if idx == 0:
            ax.set_ylabel("Ticket Price (Million Units)")
        ax.legend(loc="upper left", fontsize=8, frameon=True)

    fig.suptitle("Continuous Lead-Time Scatter & Pricing Regimes Across 3 Selected Routes", fontsize=13.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "part4_fig5_scatter_hours_vs_price_3routes.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


def run_price_trend_analysis() -> None:
    """Execute Part 4 analysis, generate 5 figures, and export summary markdown."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    SUMMARY_MD_PATH.parent.mkdir(parents=True, exist_ok=True)

    df, valid = load_and_prepare()
    n_total = len(df)
    n_valid = len(valid)
    n_neg = n_total - n_valid

    selected_routes = select_three_routes(valid)
    tracked, flight_outcomes = compute_longitudinal_tracking(valid)

    # Generate all 5 charts
    plot_fig1_market_curves(valid)
    plot_fig2_longitudinal_trajectory(tracked, flight_outcomes)
    plot_fig3_three_routes(valid, selected_routes)
    plot_fig4_route_heatmap(valid)
    plot_fig5_continuous_scatter_3routes(valid, selected_routes)

    econ_valid = valid[valid["cabin"] == "Economy"]
    biz_valid = valid[valid["cabin"] == "Business"]

    spearman_econ_norm = econ_valid["hours_to_flight"].rank().corr(econ_valid["norm_price_index"].rank())
    spearman_econ_raw = econ_valid["hours_to_flight"].rank().corr(econ_valid["price"].rank())
    spearman_biz_norm = biz_valid["hours_to_flight"].rank().corr(biz_valid["norm_price_index"].rank())

    market_econ_table = (
        econ_valid.groupby("lead_bucket", observed=False)
        .agg(
            n=("id", "count"),
            raw_median_m=("price_m", "median"),
            raw_p25_m=("price_m", lambda s: s.quantile(0.25)),
            raw_p75_m=("price_m", lambda s: s.quantile(0.75)),
            norm_median=("norm_price_index", "median"),
            norm_mean=("norm_price_index", "mean"),
            norm_p90=("norm_price_index", lambda s: s.quantile(0.90)),
        )
        .reindex(BUCKET_ORDER)
        .round(3)
        .reset_index()
    )

    market_biz_table = (
        biz_valid.groupby("lead_bucket", observed=False)
        .agg(
            n=("id", "count"),
            raw_median_m=("price_m", "median"),
            norm_median=("norm_price_index", "median"),
        )
        .reindex(BUCKET_ORDER)
        .round(3)
        .reset_index()
    )

    top12_overview = (
        econ_valid.groupby("route", as_index=False)
        .agg(
            offers=("id", "count"),
            distinct_flights=("flight_Num", "nunique"),
            median_price_m=("price_m", "median"),
            p25_m=("price_m", lambda s: s.quantile(0.25)),
            p75_m=("price_m", lambda s: s.quantile(0.75)),
            spearman_hours_vs_price=("hours_to_flight", lambda s: s.rank().corr(econ_valid.loc[s.index, "price"].rank())),
        )
        .sort_values("offers", ascending=False)
        .head(12)
        .round(3)
    )

    # Breakdown of longitudinal outcomes by whether multiple agencies were involved
    multi_agency_tracked_pct = (flight_outcomes["agencies_seen"] >= 2).mean() * 100.0 if len(flight_outcomes) > 0 else 0.0

    lines = [
        "# Ticket Price Trend Analysis Summary (Part 4)",
        "",
        "## 1. Scope & Lead-Time Coverage",
        f"- **Total Dataset Rows:** `{n_total:,}`",
        f"- **Valid Pre-Departure Rows (`hours_to_flight >= 0`):** `{n_valid:,}` (`{n_valid / n_total * 100:.2f}%`)",
        f"- **Excluded Negative Lead-Time Rows (`hours_to_flight < 0`):** `{n_neg:,}` (`{n_neg / n_total * 100:.2f}%`)",
        f"- **Max Pre-Departure Lead Time:** `{valid['hours_to_flight'].max():.1f}` hours (`{valid['days_to_flight'].max():.1f}` days)",
        f"- **Selected 3 Routes for Deep Dive:** `{selected_routes}`",
        "",
        "## 2. Market-Wide Spearman Correlations (Hours-to-Flight vs. Price)",
        "*(Negative correlation means prices rise as hours-to-flight drops toward 0.)*",
        f"- **Economy — Raw Price vs. `hours_to_flight`:** `{spearman_econ_raw:.4f}`",
        f"- **Economy — Route-Normalized Price Index vs. `hours_to_flight`:** `{spearman_econ_norm:.4f}`",
        f"- **Business — Route-Normalized Price Index vs. `hours_to_flight`:** `{spearman_biz_norm:.4f}`",
        "",
        "## 3. Market-Wide Lead-Time Table (Economy)",
        "```text",
        market_econ_table.to_string(index=False),
        "```",
        "",
        "## 4. Market-Wide Lead-Time Table (Business)",
        "```text",
        market_biz_table.to_string(index=False),
        "```",
        "",
        "## 5. Same-Flight Multi-Snapshot Tracking (Same Flight + Cabin, Span >= 2h)",
        f"- **Tracked Flight-Cabin Units:** `{len(flight_outcomes):,}` (covering `{len(tracked):,}` total observations)",
        f"- **Share Observed Across >= 2 Agencies:** `{multi_agency_tracked_pct:.1f}%`",
        "```text",
        flight_outcomes["direction"].value_counts().to_frame("count").assign(
            pct=lambda d: (d["count"] / d["count"].sum() * 100).round(2)
        ).to_string(),
        "```",
        f"- **Mean Total Price Change (Earliest -> Latest Crawl):** `{flight_outcomes['total_pct_change'].mean():.2f}%` | **Median:** `{flight_outcomes['total_pct_change'].median():.2f}%`",
        "",
        "## 6. Top 12 Routes Overview (Economy)",
        "```text",
        top12_overview.to_string(index=False),
        "```",
        "",
        "## 7. Selected 3 Routes — Bucket Breakdown (Economy)",
    ]

    for r in selected_routes:
        r_sub = econ_valid[econ_valid["route"] == r]
        r_corr = r_sub["hours_to_flight"].rank().corr(r_sub["price"].rank())
        r_tab = (
            r_sub.groupby("lead_bucket", observed=False)
            .agg(
                n=("id", "count"),
                median_m=("price_m", "median"),
                p25_m=("price_m", lambda s: s.quantile(0.25)),
                p75_m=("price_m", lambda s: s.quantile(0.75)),
                p90_m=("price_m", lambda s: s.quantile(0.90)),
            )
            .reindex(BUCKET_ORDER)
            .round(2)
            .reset_index()
        )
        lines.append(f"### Route `{r}` (Economy n=`{len(r_sub):,}`, Spearman rho=`{r_corr:.4f}`)")
        lines.append("```text")
        lines.append(r_tab.to_string(index=False))
        lines.append("```")
        lines.append("")

    SUMMARY_MD_PATH.write_text("\n".join(lines), encoding="utf-8")

    print("Part 4 price trend analysis completed successfully!")
    print(f"5 charts saved in: {FIGURES_DIR}")
    print(f"Summary report saved to: {SUMMARY_MD_PATH}")
    print(f"Tracked multi-snapshot flights: {len(flight_outcomes):,}")


if __name__ == "__main__":
    run_price_trend_analysis()