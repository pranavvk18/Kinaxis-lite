import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), "../.."))
from frontend.api_client import get

st.set_page_config(page_title="Supply vs Demand", page_icon="⚖️", layout="wide")

st.title("⚖️ Supply vs Demand Balancing")
st.caption("Exception-based planning engine. Identifies shortages, excess stock, late receipts, and unconfirmed supply.")

# ── Fetch Data ───────────────────────────────────────────────────────────────
try:
    result = get("/balancing/run")
    exceptions = result.get("exceptions", [])
    part_balances = result.get("part_balances", [])
    summary = result.get("summary", {})
except Exception as e:
    st.error(f"Could not connect to API: {e}")
    st.info("Make sure FastAPI is running on http://localhost:8000")
    st.stop()

# ── KPI Summary ──────────────────────────────────────────────────────────────
st.subheader("📌 Planning Summary")

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Parts Tracked", summary.get("total_parts_tracked", 0))
k2.metric("🔴 Shortages", summary.get("shortage_count", 0),
          delta=f"-{summary.get('shortage_count',0)}" if summary.get("shortage_count") else None,
          delta_color="inverse")
k3.metric("📦 Excess Stock", summary.get("excess_count", 0))
k4.metric("⏰ Late Receipts", summary.get("late_receipt_count", 0),
          delta=f"-{summary.get('late_receipt_count',0)}" if summary.get("late_receipt_count") else None,
          delta_color="inverse")
k5.metric("❓ Unconfirmed", summary.get("unconfirmed_count", 0))

st.markdown("---")

# ── Full Balance Sheet ────────────────────────────────────────────────────────
st.subheader("📋 Full Balance Sheet — All Parts")

if part_balances:
    bal_df = pd.DataFrame(part_balances)

    col_order = ["part_id", "part_name", "site_name", "on_hand",
                 "scheduled_receipts", "total_supply", "total_demand",
                 "net_position", "fill_rate_pct", "status"]
    bal_df = bal_df[[c for c in col_order if c in bal_df.columns]]
    bal_df.columns = [c.replace("_", " ").title() for c in bal_df.columns]

    def color_status(val):
        if val == "Shortage":
            return "background-color: #f8d7da; color: #721c24; font-weight: bold"
        elif val == "Excess":
            return "background-color: #fff3cd; color: #856404"
        elif val == "Balanced":
            return "background-color: #d4edda; color: #155724"
        return ""

    def color_net(val):
        if isinstance(val, (int, float)):
            if val < 0:
                return "color: #721c24; font-weight: bold"
            elif val > 0:
                return "color: #155724"
        return ""

    styled_bal = bal_df.style \
        .applymap(color_status, subset=["Status"]) \
        .applymap(color_net, subset=["Net Position"])

    st.dataframe(styled_bal, use_container_width=True, hide_index=True)

# ── Waterfall Chart — Supply vs Demand ───────────────────────────────────────
st.markdown("---")
st.subheader("📊 Supply vs Demand — Part Comparison")

if part_balances:
    chart_df = pd.DataFrame(part_balances)
    chart_df["label"] = chart_df["part_name"] + " @ " + chart_df["site_name"]

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Total Supply",
        x=chart_df["label"],
        y=chart_df["total_supply"],
        marker_color="#4CAF50",
        opacity=0.8,
    ))
    fig.add_trace(go.Bar(
        name="Total Demand",
        x=chart_df["label"],
        y=chart_df["total_demand"],
        marker_color="#F44336",
        opacity=0.8,
    ))
    fig.update_layout(
        barmode="group",
        title=dict(text="Total Supply vs Total Demand per Part/Site", font=dict(color="black", size=16)),
        xaxis=dict(
            title=dict(text="Part @ Site", font=dict(color="black", size=13)),
            tickfont=dict(color="black", size=11),
            tickangle=-35,
        ),
        yaxis=dict(
            title=dict(text="Quantity", font=dict(color="black", size=13)),
            tickfont=dict(color="black", size=11),
        ),
        height=420,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(color="black")),
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    st.plotly_chart(fig, use_container_width=True)

# ── Net Position Chart ────────────────────────────────────────────────────────
st.subheader("📉 Net Position (Supply minus Demand)")

if part_balances:
    net_df = pd.DataFrame(part_balances)
    net_df["label"] = net_df["part_name"] + " @ " + net_df["site_name"]
    net_df = net_df.sort_values("net_position")

    colors = ["#d32f2f" if v < 0 else "#388e3c" for v in net_df["net_position"]]

    fig2 = go.Figure(go.Bar(
        x=net_df["label"],
        y=net_df["net_position"],
        marker_color=colors,
        text=net_df["net_position"].apply(lambda x: f"{x:,.0f}"),
        textposition="outside",
    ))
    fig2.add_hline(y=0, line_dash="dash", line_color="black")
    fig2.update_layout(
        title=dict(text="Net Inventory Position (negative = shortage)", font=dict(color="black", size=16)),
        xaxis=dict(
            title=dict(text="Part @ Site", font=dict(color="black", size=13)),
            tickfont=dict(color="black", size=11),
            tickangle=-35,
        ),
        yaxis=dict(
            title=dict(text="Net Qty (Supply - Demand)", font=dict(color="black", size=13)),
            tickfont=dict(color="black", size=11),
        ),
        height=380,
        plot_bgcolor="white",
        paper_bgcolor="white",
    )
    st.plotly_chart(fig2, use_container_width=True)

st.markdown("---")

# ── Exception List ────────────────────────────────────────────────────────────
st.subheader("🚨 Exception List — Action Required")

if not exceptions:
    st.success("✅ No exceptions found! All parts are balanced.")
else:
    # Filters
    fc1, fc2 = st.columns(2)
    with fc1:
        exc_types = ["All"] + sorted(set(e["exception_type"] for e in exceptions))
        selected_type = st.selectbox("Filter by Exception Type", exc_types)
    with fc2:
        severities = ["All", "High", "Medium", "Low"]
        selected_severity = st.selectbox("Filter by Severity", severities)

    filtered = exceptions
    if selected_type != "All":
        filtered = [e for e in filtered if e["exception_type"] == selected_type]
    if selected_severity != "All":
        filtered = [e for e in filtered if e["severity"] == selected_severity]

    st.caption(f"Showing {len(filtered)} of {len(exceptions)} exceptions")

    if filtered:
        exc_df = pd.DataFrame(filtered)

        col_order = ["exception_type", "severity", "part_name", "site_name",
                     "total_supply", "total_demand", "net_position", "fill_rate_pct", "action"]
        exc_df = exc_df[[c for c in col_order if c in exc_df.columns]]
        exc_df.columns = [c.replace("_", " ").title() for c in exc_df.columns]

        def color_exception(val):
            colors = {
                "SHORTAGE": "background-color: #f8d7da; color: #721c24; font-weight: bold",
                "LATE RECEIPT": "background-color: #f8d7da; color: #721c24",
                "EXCESS STOCK": "background-color: #fff3cd; color: #856404",
                "UNCONFIRMED RECEIPT": "background-color: #cce5ff; color: #004085",
            }
            return colors.get(val, "")

        def color_severity(val):
            if val == "High":
                return "background-color: #f8d7da; color: #721c24; font-weight: bold"
            elif val == "Medium":
                return "background-color: #fff3cd; color: #856404"
            elif val == "Low":
                return "background-color: #d4edda; color: #155724"
            return ""

        styled_exc = exc_df.style \
            .applymap(color_exception, subset=["Exception Type"]) \
            .applymap(color_severity, subset=["Severity"])

        st.dataframe(styled_exc, use_container_width=True, hide_index=True)

        # Exception type breakdown donut chart
        st.markdown("---")
        st.subheader("🍩 Exception Breakdown")
        type_counts = pd.DataFrame(exceptions)["exception_type"].value_counts().reset_index()
        type_counts.columns = ["Exception Type", "Count"]

        fig3 = px.pie(
            type_counts,
            names="Exception Type",
            values="Count",
            hole=0.45,
            color_discrete_sequence=["#d32f2f", "#F44336", "#FF7043", "#1565C0"],
            title="Exception Distribution by Type",
        )
        fig3.update_traces(textposition="inside", textinfo="percent+label")
        fig3.update_layout(height=360)
        st.plotly_chart(fig3, use_container_width=True)