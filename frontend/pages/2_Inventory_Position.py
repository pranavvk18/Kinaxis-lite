import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), "../.."))
from frontend.api_client import get

st.set_page_config(page_title="Inventory Position", page_icon="📊", layout="wide")

st.title("📊 Inventory Position View")
st.caption("Time-phased projected inventory per part per site. Red = shortage, Green = healthy stock.")

# ── Controls ────────────────────────────────────────────────────────────────
col1, col2, col3 = st.columns([2, 2, 1])
with col1:
    num_weeks = st.slider("Planning Horizon (weeks)", min_value=4, max_value=26, value=8, step=1)
with col2:
    show_only_shortages = st.checkbox("🔴 Show shortages only", value=False)
with col3:
    st.markdown("<br>", unsafe_allow_html=True)
    refresh = st.button("🔄 Refresh")

# ── Fetch Data ───────────────────────────────────────────────────────────────
try:
    endpoint = f"/inventory/position?num_weeks={num_weeks}"
    response = get(endpoint)
    data = response.get("data", [])
except Exception as e:
    st.error(f"Could not connect to API: {e}")
    st.info("Make sure FastAPI is running on http://localhost:8000")
    st.stop()

if not data:
    st.warning("No inventory data found. Make sure you've run the seed script.")
    st.stop()

# Filter if checkbox ticked
if show_only_shortages:
    data = [r for r in data if r["has_shortage"]]
    if not data:
        st.success("✅ No shortages found across all parts and sites!")
        st.stop()

# ── KPI Summary Bar ─────────────────────────────────────────────────────────
total = len(data)
shortage_count = sum(1 for r in data if r["has_shortage"])
healthy_count = total - shortage_count

k1, k2, k3 = st.columns(3)
k1.metric("Total Part-Site Combinations", total)
k2.metric("🔴 With Shortages", shortage_count, delta=f"-{shortage_count}" if shortage_count else None, delta_color="inverse")
k3.metric("🟢 Healthy Stock", healthy_count)

st.markdown("---")

# ── Build flat DataFrame for the grid ───────────────────────────────────────
rows = []
week_labels = []

for record in data:
    row = {
        "Part ID": record["part_id"],
        "Part Name": record["part_name"],
        "Site": record["site_name"],
        "On Hand": record["on_hand"],
    }
    for week_label, qty in record["weekly_position"].items():
        row[week_label] = qty
        if week_label not in week_labels:
            week_labels.append(week_label)
    rows.append(row)

df = pd.DataFrame(rows)

# ── Styled Grid ──────────────────────────────────────────────────────────────
st.subheader("📋 Projected Inventory Grid")

def color_cells(val):
    if isinstance(val, (int, float)):
        if val < 0:
            return "background-color: #f8d7da; color: #721c24; font-weight: bold"
        elif val == 0:
            return "background-color: #fff3cd; color: #856404"
        elif val > 0:
            return "background-color: #d4edda; color: #155724"
    return ""

styled_df = df.style.applymap(color_cells, subset=week_labels)
st.dataframe(styled_df, use_container_width=True, hide_index=True, height=400)

st.caption("🔴 Negative = Shortage  |  🟡 Zero = At Risk  |  🟢 Positive = Healthy")

st.markdown("---")

# ── Part Detail Drill-Down ───────────────────────────────────────────────────
st.subheader("🔍 Part Detail — Supply & Demand Breakdown")

part_options = {f"{r['part_name']} @ {r['site_name']}": r for r in data}
selected_label = st.selectbox("Select a Part + Site to inspect", list(part_options.keys()))
selected = part_options[selected_label]

d1, d2, d3 = st.columns(3)
d1.metric("On Hand", f"{selected['on_hand']:,.0f}")
d2.metric("Has Shortage", "⚠️ Yes" if selected["has_shortage"] else "✅ No")
d3.metric("Part ID", selected["part_id"])

# Build line chart: projected stock + supply + demand bars
weeks = list(selected["weekly_position"].keys())
projected = list(selected["weekly_position"].values())
supply = list(selected["weekly_supply"].values())
demand = list(selected["weekly_demand"].values())

fig = go.Figure()

fig.add_trace(go.Bar(
    x=weeks, y=supply,
    name="Supply (Receipts)",
    marker_color="#4CAF50",
    opacity=0.6,
))

fig.add_trace(go.Bar(
    x=weeks, y=demand,
    name="Demand (Orders)",
    marker_color="#F44336",
    opacity=0.6,
))

fig.add_trace(go.Scatter(
    x=weeks, y=projected,
    name="Projected Stock",
    mode="lines+markers",
    line=dict(color="#1565C0", width=3),
    marker=dict(size=8),
))

fig.add_hline(y=0, line_dash="dash", line_color="red", annotation_text="Zero Stock Line")

fig.update_layout(
    title=f"Week-by-Week Position: {selected['part_name']} @ {selected['site_name']}",
    xaxis_title="Week",
    yaxis_title="Quantity",
    barmode="group",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    height=420,
    plot_bgcolor="white",
    paper_bgcolor="white",
)

st.plotly_chart(fig, use_container_width=True)

# ── Heatmap View ─────────────────────────────────────────────────────────────
st.markdown("---")
st.subheader("🌡️ Inventory Heatmap — All Parts")

heatmap_df = df.set_index(["Part Name", "Site"])[week_labels]

fig2 = px.imshow(
    heatmap_df,
    color_continuous_scale=[
        [0.0, "#d32f2f"],
        [0.3, "#ff7043"],
        [0.5, "#fff176"],
        [0.75, "#aed581"],
        [1.0, "#388e3c"],
    ],
    aspect="auto",
    title="Projected Inventory Heatmap (Red = Shortage, Green = Healthy)",
    labels={"color": "Qty"},
)

fig2.update_layout(height=max(300, len(heatmap_df) * 40 + 100))
st.plotly_chart(fig2, use_container_width=True)