import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), "../.."))
from frontend.api_client import get, post, delete

st.set_page_config(page_title="Demand Forecasting", page_icon="📈", layout="wide")

st.title("📈 Demand Forecasting")
st.caption("Historical demand → future forecast using Weighted Moving Average with trend detection.")

# ── Load parts list for selector ─────────────────────────────────────────────
try:
    parts = get("/parts/")
except Exception as e:
    st.error(f"Could not connect to API: {e}")
    st.info("Make sure FastAPI is running on http://localhost:8000")
    st.stop()

if not parts:
    st.warning("No parts found. Make sure you've run the seed script.")
    st.stop()

part_options = {f"{p['part_id']} — {p['name']}": p["part_id"] for p in parts}

# ── Sidebar Controls ──────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Forecast Settings")
    selected_label = st.selectbox("Select Part", list(part_options.keys()))
    selected_part_id = part_options[selected_label]

    forecast_weeks = st.slider("Forecast Horizon (weeks)", min_value=4, max_value=26, value=8, step=1)

    st.markdown("---")
    st.subheader("✏️ Manual Override")
    st.caption("Override a specific forecast week with your own value.")

    override_week = st.text_input("Week label (e.g. 14 Apr 2025)")
    override_qty = st.number_input("Override Quantity", min_value=0.0, step=1.0, value=0.0)

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("✅ Set Override"):
            if override_week.strip():
                try:
                    post("/forecasting/override", {
                        "part_id": selected_part_id,
                        "week_label": override_week.strip(),
                        "quantity": override_qty,
                    })
                    st.success("Override saved!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Failed: {e}")
            else:
                st.warning("Enter a week label first.")
    with col_b:
        if st.button("🗑️ Clear All"):
            try:
                delete(f"/forecasting/override/{selected_part_id}")
                st.success("Overrides cleared!")
                st.rerun()
            except Exception as e:
                st.error(f"Failed: {e}")

# ── Fetch Forecast Data ───────────────────────────────────────────────────────
try:
    data = get(f"/forecasting/run/{selected_part_id}?forecast_weeks={forecast_weeks}")
except Exception as e:
    st.error(f"Forecast API error: {e}")
    st.stop()

if "error" in data and not data.get("actuals"):
    st.warning(f"⚠️ {data['error']}")
    st.info("Add more Demand Orders for this part in the Data Model Manager and try again.")
    st.stop()

actuals   = data.get("actuals", [])
forecast  = data.get("forecast", [])
summary   = data.get("summary", {})
overrides = data.get("overrides", {})
part_name = data.get("part_name", selected_part_id)

# ── KPI Summary Cards ─────────────────────────────────────────────────────────
st.subheader(f"📦 {part_name}  (`{selected_part_id}`)")

k1, k2, k3, k4 = st.columns(4)
k1.metric("Historical Weeks", summary.get("total_historical_weeks", 0))
k2.metric("Avg Weekly Actual", f"{summary.get('avg_weekly_actual_demand', 0):,.0f} units")
k3.metric("Avg Weekly Forecast", f"{summary.get('avg_weekly_forecast', 0):,.0f} units")
k4.metric("Demand Trend", summary.get("trend_direction", "N/A"))

if overrides:
    st.info(f"✏️ {len(overrides)} manual override(s) active for this part.")

st.markdown("---")

# ── Main Forecast Chart ───────────────────────────────────────────────────────
st.subheader("📊 Actuals vs Forecast")

fig = go.Figure()

# Actuals line
if actuals:
    act_weeks = [a["week"] for a in actuals]
    act_qty   = [a["quantity"] for a in actuals]

    fig.add_trace(go.Scatter(
        x=act_weeks,
        y=act_qty,
        name="Actual Demand",
        mode="lines+markers",
        line=dict(color="#1565C0", width=3),
        marker=dict(size=8, symbol="circle"),
    ))

# Confidence band (fill between upper and lower)
if forecast:
    fc_weeks  = [f["week"] for f in forecast]
    fc_qty    = [f["forecast"] for f in forecast]
    fc_adj    = [f["adjusted_forecast"] for f in forecast]
    fc_upper  = [f["upper_bound"] for f in forecast]
    fc_lower  = [f["lower_bound"] for f in forecast]
    is_override = [f["is_override"] for f in forecast]

    # Confidence band
    fig.add_trace(go.Scatter(
        x=fc_weeks + fc_weeks[::-1],
        y=fc_upper + fc_lower[::-1],
        fill="toself",
        fillcolor="rgba(255, 152, 0, 0.15)",
        line=dict(color="rgba(255,255,255,0)"),
        name="Confidence Band",
        showlegend=True,
    ))

    # Base forecast line
    fig.add_trace(go.Scatter(
        x=fc_weeks,
        y=fc_qty,
        name="Forecast",
        mode="lines+markers",
        line=dict(color="#FF6F00", width=2, dash="dot"),
        marker=dict(size=7, symbol="diamond"),
    ))

    # Adjusted forecast (with overrides) — only show if overrides exist
    if any(is_override):
        fig.add_trace(go.Scatter(
            x=fc_weeks,
            y=fc_adj,
            name="Adjusted Forecast (Override)",
            mode="lines+markers",
            line=dict(color="#7B1FA2", width=2, dash="dash"),
            marker=dict(size=9, symbol="star"),
        ))

    # Mark overridden weeks with a vertical dot
    override_weeks = [fc_weeks[i] for i, o in enumerate(is_override) if o]
    override_vals  = [fc_adj[i]   for i, o in enumerate(is_override) if o]
    if override_weeks:
        fig.add_trace(go.Scatter(
            x=override_weeks,
            y=override_vals,
            name="Manual Override Points",
            mode="markers",
            marker=dict(size=14, color="#7B1FA2", symbol="star"),
        ))

# Divider line between actuals and forecast
# Divider line between actuals and forecast
if actuals and forecast:
    boundary = actuals[-1]["week"]
    fig.add_vline(
        x=boundary,
        line_dash="dash",
        line_color="gray",
    )
    fig.add_annotation(
        x=boundary,
        y=1,
        yref="paper",
        text="◀ Actuals  |  Forecast ▶",
        showarrow=False,
        font=dict(color="gray", size=12),
        bgcolor="white",
        bordercolor="gray",
        borderwidth=1,
        xanchor="center",
        yanchor="bottom",
    )

fig.update_layout(
    title=dict(
        text=f"Demand Forecast — {part_name}",
        font=dict(color="black", size=17),
    ),
    xaxis=dict(
        title=dict(text="Week", font=dict(color="black", size=13)),
        tickfont=dict(color="black", size=11),
        tickangle=-35,
    ),
    yaxis=dict(
        title=dict(text="Quantity (units)", font=dict(color="black", size=13)),
        tickfont=dict(color="black", size=11),
    ),
    legend=dict(
        orientation="h",
        yanchor="bottom", y=1.02,
        xanchor="right", x=1,
        font=dict(color="black"),
    ),
    height=460,
    plot_bgcolor="white",
    paper_bgcolor="white",
    hovermode="x unified",
)

st.plotly_chart(fig, use_container_width=True)

# ── Actuals & Forecast Tables side by side ────────────────────────────────────
st.markdown("---")
st.subheader("📋 Data Tables")

tab1, tab2 = st.tabs(["📅 Historical Actuals", "🔮 Forecast Values"])

with tab1:
    if actuals:
        act_df = pd.DataFrame(actuals)
        act_df.columns = ["Week", "Actual Demand"]
        act_df["Actual Demand"] = act_df["Actual Demand"].apply(lambda x: f"{x:,.0f}")
        st.dataframe(act_df, use_container_width=True, hide_index=True)
    else:
        st.info("No historical demand data for this part.")

with tab2:
    if forecast:
        fc_df = pd.DataFrame(forecast)
        fc_df = fc_df[["week", "forecast", "lower_bound", "upper_bound", "adjusted_forecast", "is_override"]]
        fc_df.columns = ["Week", "Forecast", "Lower Bound", "Upper Bound", "Adjusted Forecast", "Override?"]

        def highlight_override(row):
            if row["Override?"]:
                return ["background-color: #ede7f6; color: #4a148c"] * len(row)
            return [""] * len(row)

        fc_df_display = fc_df.copy()
        for col in ["Forecast", "Lower Bound", "Upper Bound", "Adjusted Forecast"]:
            fc_df_display[col] = fc_df_display[col].apply(lambda x: f"{x:,.0f}")

        styled_fc = fc_df_display.style.apply(highlight_override, axis=1)
        st.dataframe(styled_fc, use_container_width=True, hide_index=True)
        st.caption("🟣 Purple rows = manual override applied")

st.markdown("---")

# ── All Parts Forecast Summary ────────────────────────────────────────────────
st.subheader("🗂️ All Parts — Forecast Summary")
st.caption("Overview of demand trends across all parts. Parts with insufficient data are flagged.")

try:
    all_summaries = get("/forecasting/summary?forecast_weeks=4")
    if all_summaries:
        sum_df = pd.DataFrame(all_summaries)
        sum_df.columns = [c.replace("_", " ").title() for c in sum_df.columns]

        def color_trend(val):
            if "Growing" in str(val):
                return "color: #155724; font-weight: bold"
            elif "Declining" in str(val):
                return "color: #721c24; font-weight: bold"
            elif "Stable" in str(val):
                return "color: #004085"
            return "color: gray"

        def color_data(val):
            if val is True:
                return "color: #155724"
            elif val is False:
                return "color: #721c24"
            return ""

        styled_sum = sum_df.style \
            .applymap(color_trend, subset=["Trend"]) \
            .applymap(color_data, subset=["Data Available"])

        st.dataframe(styled_sum, use_container_width=True, hide_index=True)

        # Trend bar chart
        st.markdown("---")
        st.subheader("📊 Average Weekly Forecast vs Actual — All Parts")

        chart_df = pd.DataFrame(all_summaries)
        chart_df = chart_df[chart_df["data_available"] == True]

        if not chart_df.empty:
            fig2 = go.Figure()
            fig2.add_trace(go.Bar(
                name="Avg Weekly Actual",
                x=chart_df["part_name"],
                y=chart_df["avg_weekly_demand"],
                marker_color="#1565C0",
                opacity=0.8,
            ))
            fig2.add_trace(go.Bar(
                name="Avg Weekly Forecast",
                x=chart_df["part_name"],
                y=chart_df["avg_weekly_forecast"],
                marker_color="#FF6F00",
                opacity=0.8,
            ))
            fig2.update_layout(
                barmode="group",
                title=dict(text="Actual vs Forecast Demand by Part", font=dict(color="black", size=16)),
                xaxis=dict(
                    title=dict(text="Part", font=dict(color="black", size=13)),
                    tickfont=dict(color="black", size=11),
                    tickangle=-30,
                ),
                yaxis=dict(
                    title=dict(text="Avg Weekly Quantity", font=dict(color="black", size=13)),
                    tickfont=dict(color="black", size=11),
                ),
                legend=dict(font=dict(color="black")),
                height=400,
                plot_bgcolor="white",
                paper_bgcolor="white",
            )
            st.plotly_chart(fig2, use_container_width=True)

except Exception as e:
    st.warning(f"Could not load all-parts summary: {e}")