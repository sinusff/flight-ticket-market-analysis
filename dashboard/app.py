"""
Step 6 (Part 3): Interactive One-Page Aviation Regulatory Dashboard.
Built with Streamlit and Plotly for monitoring airline ticket supply,
route pricing behavior, airline capacity share, and OTA pricing dispersion.

Run from project root:
    streamlit run dashboard/app.py
"""

from pathlib import Path
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st


# -----------------------------------------------------------------------------
# Page Configuration & Paths
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="Aviation Market Regulatory Dashboard",
    page_icon="✈️",
    layout="wide",
    initial_sidebar_state="expanded",
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "data" / "processed" / "tickets_cleaned.csv"


@st.cache_data
def load_data() -> pd.DataFrame:
    """Load and lightly enrich the cleaned ticket dataset for fast dashboard rendering."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Cleaned dataset not found at: {DATA_PATH}")

    df = pd.read_csv(
        DATA_PATH,
        parse_dates=["flight_date", "crawled_at", "dep_datetime"],
        dtype={"flight_Num": "Int64"},
    )

    # Convert price to millions for cleaner axis labels while preserving exact values
    df["price_m"] = df["price"] / 1_000_000.0

    # Safe string key for flight_Num so missing flight numbers are still counted explicitly
    df["_fnum_key"] = df["flight_Num"].astype(str)
    df["flight_id_key"] = (
        df["flight_date"].dt.strftime("%Y-%m-%d")
        + "|"
        + df["dep_time_str"].astype(str)
        + "|"
        + df["_fnum_key"]
        + "|"
        + df["route"].astype(str)
        + "|"
        + df["Airline_Code"].astype(str)
    )
    df["flight_cabin_key"] = df["flight_id_key"] + "|" + df["cabin"].astype(str)
    return df


def apply_filters(df: pd.DataFrame) -> pd.DataFrame:
    """Render sidebar controls and return the filtered dataframe."""
    st.sidebar.header("Dashboard Filters")
    st.sidebar.caption("Leave multiselect boxes empty to include all items.")

    # 1. Time Range Filter (flight_date)
    min_date = df["flight_date"].min().date()
    max_date = df["flight_date"].max().date()
    selected_dates = st.sidebar.date_input(
        "Flight Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    if isinstance(selected_dates, (tuple, list)):
        if len(selected_dates) == 2:
            start_date, end_date = selected_dates
        elif len(selected_dates) == 1:
            start_date = end_date = selected_dates[0]
        else:
            start_date, end_date = min_date, max_date
    else:
        start_date = end_date = selected_dates

    # 2. Flight Route Filter (sorted by offer volume)
    route_options = df["route"].value_counts().index.tolist()
    selected_routes = st.sidebar.multiselect(
        "Flight Route (origin-dest)",
        options=route_options,
        default=[],
        placeholder="All routes",
    )

    # 3. Airline Filter (sorted numerically)
    airline_options = sorted(df["Airline_Code"].unique().tolist())
    selected_airlines = st.sidebar.multiselect(
        "Airline Code",
        options=airline_options,
        default=[],
        placeholder="All airlines",
    )

    # 4. Ticket-Selling Website Filter
    agency_options = df["Agancy"].value_counts().index.tolist()
    selected_agencies = st.sidebar.multiselect(
        "Ticket-Selling Website (Agancy)",
        options=agency_options,
        default=[],
        placeholder="All websites",
    )

    # 5. Bonus Cabin Class Filter
    cabin_options = sorted(df["cabin"].unique().tolist())
    selected_cabins = st.sidebar.multiselect(
        "Cabin Class",
        options=cabin_options,
        default=[],
        placeholder="All cabin classes",
    )

    # Apply filter masks
    mask = (df["flight_date"].dt.date >= start_date) & (df["flight_date"].dt.date <= end_date)
    if selected_routes:
        mask &= df["route"].isin(selected_routes)
    if selected_airlines:
        mask &= df["Airline_Code"].isin(selected_airlines)
    if selected_agencies:
        mask &= df["Agancy"].isin(selected_agencies)
    if selected_cabins:
        mask &= df["cabin"].isin(selected_cabins)

    return df.loc[mask].copy()


def render_kpis(fdf: pd.DataFrame) -> None:
    """Display top-level market monitoring KPIs."""
    total_offers = len(fdf)
    distinct_flights = fdf["flight_id_key"].nunique()
    active_routes = fdf["route"].nunique()
    active_airlines = fdf["Airline_Code"].nunique()
    median_price_m = fdf["price_m"].median()
    p25_m = fdf["price_m"].quantile(0.25)
    p75_m = fdf["price_m"].quantile(0.75)

    prices_per_flight = fdf.groupby("flight_cabin_key")["price"].nunique()
    avg_distinct_prices = prices_per_flight.mean() if len(prices_per_flight) > 0 else 0.0
    multi_price_pct = (
        (prices_per_flight > 1).mean() * 100.0 if len(prices_per_flight) > 0 else 0.0
    )

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Listed Offers", f"{total_offers:,}", help="Total crawled ticket records matching filters")
    c2.metric("Distinct Flights", f"{distinct_flights:,}", help="Unique (date, dep_time, flight_Num, route, airline)")
    c3.metric("Active Routes", f"{active_routes:,}", f"{active_airlines} airlines active")
    c4.metric("Median Ticket Price", f"{median_price_m:,.1f}M", f"IQR: {p25_m:,.1f}M - {p75_m:,.1f}M")
    c5.metric(
        "Avg Distinct Prices / Flight",
        f"{avg_distinct_prices:.2f}",
        f"{multi_price_pct:.1f}% flights have >1 price",
    )


def chart_routes_volume(fdf: pd.DataFrame) -> go.Figure:
    """Chart 1: Top 15 routes by distinct scheduled flights and total crawled offers."""
    route_agg = (
        fdf.groupby("route", as_index=False)
        .agg(
            distinct_flights=("flight_id_key", "nunique"),
            total_offers=("id", "count"),
        )
        .sort_values("distinct_flights", ascending=False)
        .head(15)
        .sort_values("distinct_flights", ascending=True)
    )

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=route_agg["route"],
            x=route_agg["distinct_flights"],
            name="Distinct Flights",
            orientation="h",
            marker_color="#1f77b4",
            text=route_agg["distinct_flights"],
            textposition="auto",
        )
    )
    fig.add_trace(
        go.Bar(
            y=route_agg["route"],
            x=route_agg["total_offers"],
            name="Total Crawled Offers",
            orientation="h",
            marker_color="#aec7e8",
            text=route_agg["total_offers"],
            textposition="auto",
        )
    )
    fig.update_layout(
        title="1. Supply Volume by Top 15 Routes (Distinct Flights vs. Offers)",
        barmode="group",
        xaxis_title="Count",
        yaxis_title="Route",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=430,
        margin=dict(l=10, r=10, t=70, b=30),
    )
    return fig


def chart_distinct_prices_per_flight(fdf: pd.DataFrame) -> go.Figure:
    """Chart 2: Distribution of how many distinct prices were offered per flight & cabin."""
    counts = fdf.groupby("flight_cabin_key")["price"].nunique()
    bucketed = counts.clip(upper=5).map({1: "1 Price", 2: "2 Prices", 3: "3 Prices", 4: "4 Prices", 5: "5+ Prices"})
    order = ["1 Price", "2 Prices", "3 Prices", "4 Prices", "5+ Prices"]
    dist = bucketed.value_counts().reindex(order, fill_value=0).reset_index()
    dist.columns = ["distinct_price_bucket", "flight_count"]
    total_flights = dist["flight_count"].sum()
    dist["share_pct"] = (dist["flight_count"] / total_flights * 100.0).round(1) if total_flights > 0 else 0.0

    fig = px.bar(
        dist,
        x="distinct_price_bucket",
        y="flight_count",
        text=dist.apply(lambda r: f"{int(r['flight_count']):,}<br>({r['share_pct']}%)", axis=1),
        color="distinct_price_bucket",
        color_discrete_sequence=["#2ca02c", "#98df8a", "#ffbb78", "#ff7f0e", "#d62728"],
        title="2. Distinct Prices Offered per Flight (Flight + Cabin)",
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    max_y = float(dist["flight_count"].max()) if len(dist) > 0 else 1.0
    fig.update_yaxes(range=[0, max_y * 1.22])
    fig.update_layout(
        showlegend=False,
        xaxis_title="Number of Distinct Prices Offered",
        yaxis_title="Number of Flight-Cabin Units",
        height=430,
        margin=dict(l=10, r=10, t=70, b=30),
    )
    return fig


def chart_route_price_distribution(fdf: pd.DataFrame) -> go.Figure:
    """Chart 3: Ticket price distribution across Top 12 routes separated by cabin class."""
    top_routes = fdf["route"].value_counts().head(12).index.tolist()
    sub = fdf[fdf["route"].isin(top_routes)].copy()

    route_order = (
        sub.groupby("route")["price_m"]
        .median()
        .sort_values(ascending=True)
        .index.tolist()
    )

    fig = px.box(
        sub,
        x="price_m",
        y="route",
        color="cabin",
        category_orders={"route": route_order},
        orientation="h",
        points="outliers",
        title="3. Ticket Price Distribution Across Top 12 Routes (by Cabin)",
        labels={"price_m": "Price (Million Units)", "route": "Route", "cabin": "Cabin"},
        color_discrete_map={
            "Economy": "#1f77b4",
            "Business": "#ff7f0e",
            "PremiumEconomy": "#2ca02c",
        },
    )
    fig.update_layout(
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=460,
        margin=dict(l=10, r=10, t=70, b=30),
    )
    return fig


def chart_airline_supply_comparison(fdf: pd.DataFrame) -> go.Figure:
    """Chart 4: Top 15 airlines by distinct flights supplied, colored by median price."""
    airline_agg = (
        fdf.groupby("Airline_Code", as_index=False)
        .agg(
            distinct_flights=("flight_id_key", "nunique"),
            total_offers=("id", "count"),
            routes_served=("route", "nunique"),
            median_price_m=("price_m", "median"),
        )
        .sort_values("distinct_flights", ascending=False)
        .head(15)
        .sort_values("distinct_flights", ascending=True)
    )
    airline_agg["airline_label"] = "Airline " + airline_agg["Airline_Code"].astype(str)

    fig = px.bar(
        airline_agg,
        x="distinct_flights",
        y="airline_label",
        color="median_price_m",
        orientation="h",
        text="distinct_flights",
        color_continuous_scale="YlOrRd",
        hover_data={
            "airline_label": False,
            "distinct_flights": ":,",
            "total_offers": ":,",
            "routes_served": ":,",
            "median_price_m": ":.1f",
        },
        title="4. Airline Supply Comparison — Top 15 Airlines (Color = Median Price)",
        labels={
            "distinct_flights": "Distinct Flights Supplied",
            "airline_label": "Airline",
            "median_price_m": "Median Price (M)",
        },
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    max_x = float(airline_agg["distinct_flights"].max()) if len(airline_agg) > 0 else 1.0
    fig.update_xaxes(range=[0, max_x * 1.15])
    fig.update_layout(
        height=460,
        margin=dict(l=10, r=10, t=70, b=30),
    )
    return fig


def chart_agency_pricing_behavior(fdf: pd.DataFrame) -> go.Figure:
    """
    Chart 5: Two-panel comparison of ticket-selling websites (Agancy):
      Left  - Overall price distribution per agency (Box plot).
      Right - Same-flight cross-agency average % premium above lowest peer price
              within aligned 2-hour crawl windows.
    """
    fig = make_subplots(
        rows=1,
        cols=2,
        subplot_titles=(
            "Offer Price Distribution (M)",
            "Avg % Above Same-Flight Min (2h)",
        ),
        horizontal_spacing=0.16,
    )
    # Reduce subplot title font size so titles never collide
    fig.update_annotations(font_size=11)

    agency_order = fdf.groupby("Agancy")["price_m"].median().sort_values().index.tolist()
    palette = {"se": "#1f77b4", "fl": "#ff7f0e", "al": "#d62728", "sn": "#2ca02c", "ti": "#9467bd"}

    for ag in agency_order:
        sub_ag = fdf[fdf["Agancy"] == ag]
        fig.add_trace(
            go.Box(
                y=sub_ag["price_m"],
                name=f"{ag} (n={len(sub_ag):,})",
                marker_color=palette.get(ag, "#7f7f7f"),
                boxmean=True,
                showlegend=False,
            ),
            row=1,
            col=1,
        )

    # Compare agencies listing the exact same flight & cabin within the same 2-hour crawl window
    valid_fn = fdf[fdf["flight_Num"].notna()].copy()
    if not valid_fn.empty:
        valid_fn["crawl_2h"] = valid_fn["crawled_at"].dt.floor("2h")
        grp_counts = valid_fn.groupby(["flight_cabin_key", "crawl_2h"])["Agancy"].transform("nunique")
        multi_ag = valid_fn[grp_counts >= 2].copy()
    else:
        multi_ag = pd.DataFrame()

    if not multi_ag.empty:
        multi_ag["flight_min_price"] = multi_ag.groupby(["flight_cabin_key", "crawl_2h"])["price"].transform("min")
        multi_ag["pct_above_min"] = (
            (multi_ag["price"] - multi_ag["flight_min_price"]) / multi_ag["flight_min_price"] * 100.0
        )
        ag_markup = (
            multi_ag.groupby("Agancy", as_index=False)
            .agg(
                mean_pct_above_min=("pct_above_min", "mean"),
                matched_offers=("id", "count"),
            )
            .sort_values("mean_pct_above_min", ascending=False)
        )
        fig.add_trace(
            go.Bar(
                x=ag_markup["Agancy"],
                y=ag_markup["mean_pct_above_min"].round(2),
                marker_color=[palette.get(a, "#7f7f7f") for a in ag_markup["Agancy"]],
                text=ag_markup.apply(
                    lambda r: f"+{r['mean_pct_above_min']:.1f}%<br>(n={int(r['matched_offers'])})", axis=1
                ),
                textposition="outside",
                cliponaxis=False,
                showlegend=False,
            ),
            row=1,
            col=2,
        )
        max_markup = max(float(ag_markup["mean_pct_above_min"].max()), 1.0)
        fig.update_yaxes(range=[0, max_markup * 1.32], row=1, col=2)
    else:
        fig.add_annotation(
            text="Select ≥2 agencies with overlapping<br>flights to compare markups",
            xref="x2 domain",
            yref="y2 domain",
            x=0.5,
            y=0.5,
            showarrow=False,
            font=dict(size=11),
        )

    fig.update_yaxes(title_text="Price (Million Units)", row=1, col=1)
    fig.update_yaxes(title_text="Mean % Above Flight Min", row=1, col=2)
    fig.update_layout(
        title="5. Ticket-Selling Website (Agancy) Pricing Behavior",
        height=440,
        margin=dict(l=10, r=10, t=85, b=30),
    )
    return fig


def chart_daily_market_trend(fdf: pd.DataFrame) -> go.Figure:
    """Chart 6: Daily distinct flights and median ticket price across flight dates."""
    daily = (
        fdf.groupby("flight_date", as_index=False)
        .agg(
            distinct_flights=("flight_id_key", "nunique"),
            total_offers=("id", "count"),
            median_price_m=("price_m", "median"),
        )
        .sort_values("flight_date")
    )

    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=daily["flight_date"],
            y=daily["distinct_flights"],
            name="Distinct Flights",
            marker_color="#aec7e8",
            opacity=0.85,
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=daily["flight_date"],
            y=daily["median_price_m"],
            name="Median Price (M)",
            mode="lines+markers",
            line=dict(color="#d62728", width=3),
            marker=dict(size=7),
        ),
        secondary_y=True,
    )

    fig.update_layout(
        title="6. Daily Flight Supply & Median Price Across Scheduled Dates",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        height=440,
        margin=dict(l=10, r=10, t=80, b=30),
    )
    fig.update_xaxes(title_text="Flight Date")
    fig.update_yaxes(title_text="Distinct Flights", secondary_y=False)
    fig.update_yaxes(title_text="Median Price (Million Units)", secondary_y=True)
    return fig


def main() -> None:
    """Main entry point for the single-page Streamlit regulatory dashboard."""
    # Flexbox header keeps wrapped title text cleanly aligned beside the icon
    st.markdown(
        """
        <div style="display: flex; align-items: flex-start; gap: 12px; margin-bottom: 6px;">
            <span style="font-size: 2.1rem; line-height: 1.15;">✈️</span>
            <h1 style="margin: 0; padding: 0; font-size: 2.05rem; line-height: 1.2;">
                Aviation Ticket Supply &amp; Pricing Regulatory Dashboard
            </h1>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption(
        "Live Market Intelligence for Aviation Regulators — Track route capacity, "
        "airline pricing dynamics, and portal markups at a glance (prices in Millions)."
    )

    df = load_data()
    fdf = apply_filters(df)

    if fdf.empty:
        st.warning("No records match the selected filters. Please broaden your filter criteria.")
        return

    st.info(
        f"Displaying **{len(fdf):,}** of **{len(df):,}** total crawled offers "
        f"({len(fdf) / len(df) * 100:.1f}% of dataset)."
    )

    render_kpis(fdf)
    st.divider()

    # Row 1: Route volume & Price dispersion per flight
    col1, col2 = st.columns(2)
    with col1:
        st.plotly_chart(chart_routes_volume(fdf), use_container_width=True)
    with col2:
        st.plotly_chart(chart_distinct_prices_per_flight(fdf), use_container_width=True)

    # Row 2: Route price distribution & Airline supply comparison
    col3, col4 = st.columns(2)
    with col3:
        st.plotly_chart(chart_route_price_distribution(fdf), use_container_width=True)
    with col4:
        st.plotly_chart(chart_airline_supply_comparison(fdf), use_container_width=True)

    # Row 3: Website pricing behavior & Daily market trend
    col5, col6 = st.columns(2)
    with col5:
        st.plotly_chart(chart_agency_pricing_behavior(fdf), use_container_width=True)
    with col6:
        st.plotly_chart(chart_daily_market_trend(fdf), use_container_width=True)


if __name__ == "__main__":
    main()