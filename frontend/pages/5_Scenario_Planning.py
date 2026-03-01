import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import sys, os

sys.path.append(os.path.join(os.path.dirname(__file__), "../.."))
from frontend.api_client import get, post, delete

st.set_page_config(page_title="Scenario Planning", page_icon="🔀", layout="wide")

st.title("🔀 Scenario Planning — What-If Analysis")
st.caption("Clone the current base plan, tweak parameters, and compare outcomes side by side.")

# ── Helper ────────────────────────────────────────────────────────────────────
def load_scenarios():
    try:
        return get("/scenarios/")
    except:
        return []

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["➕ Create Scenario", "📋 Saved Scenarios", "📊 Compare"])

# ═══════════════════════════════════════════════════════════════════════════════
# TAB 1 — Create Scenario
# ═══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.subheader("➕ Create New Scenario")
    st.markdown("Adjust the parameters below. The engine will snapshot your current plan and apply these changes.")

    c1, c2 = st.columns(2)
    with c1:
        sc_name = st.text_input("Scenario Name", placeholder="e.g. Demand Spike +20%")
        sc_desc = st.text_input("Description (optional)", placeholder="e.g. Testing Q3 surge impact")

    st.markdown("---")
    st.subheader("⚙️ Scenario Parameters")

    p1, p2 = st.columns(2)
    with p1:
        demand_pct = st.slider(
            "📦 Demand Change (%)",
            min_value=-50, max_value=100, value=0, step=5,
            help="Positive = demand increases, Negative = demand decreases"
        )
        supply_delay = st.slider(
            "🚚 Supply Delay (days)",
            min_value=0, max_value=60, value=0, step=1,
            help="Pushes all scheduled receipt dates forward by this many days"
        )

    with p2:
        onhand_adj = st.number_input(
            "🏭 On-Hand Adjustment (units)",
            min_value=-10000.0, max_value=10000.0, value=0.0, step=50.0,
            help="Add or subtract a flat quantity from all on-hand records"
        )
        lead_factor = st.slider(
            "⏱️ Lead Time Factor (multiplier)",
            min_value=0.5, max_value=3.0, value=1.0, step=0.1,
            help="1.0 = no change, 1.5 = 50% longer lead times, 0.5 = 50% shorter"
        )

    # Preview what these params mean
    st.markdown("---")
    st.subheader("👁️ Parameter Summary")
    prev1, prev2, prev3, prev4 = st.columns(4)
    prev1.metric("Demand Change", f"{'+' if demand_pct >= 0 else ''}{demand_pct}%",
                 delta_color="inverse" if demand_pct > 0 else "normal")
    prev2.metric("Supply Delay", f"{supply_delay} days",
                 delta_color="inverse" if supply_delay > 0 else "off")
    prev3.metric("On-Hand Adj.", f"{'+' if onhand_adj >= 0 else ''}{onhand_adj:,.0f} units")
    prev4.metric("Lead Time Factor", f"{lead_factor}x",
                 delta_color="inverse" if lead_factor > 1 else "normal")

    st.markdown("")
    create_btn = st.button("🚀 Run Scenario", type="primary", use_container_width=True)

    if create_btn:
        if not sc_name.strip():
            st.error("Please enter a scenario name.")
        else:
            with st.spinner("Running scenario engine..."):
                try:
                    result = post("/scenarios/", {
                        "name": sc_name.strip(),
                        "description": sc_desc.strip(),
                        "params": {
                            "demand_change_pct": float(demand_pct),
                            "supply_delay_days": int(supply_delay),
                            "onhand_adjustment": float(onhand_adj),
                            "lead_time_factor": float(lead_factor),
                        }
                    })
                    st.success(f"✅ Scenario **{sc_name}** created! (ID: `{result['scenario_id']}`)")

                    # Show quick results
                    summary = result["results"]["summary"]
                    r1, r2, r3, r4 = st.columns(4)
                    r1.metric("Parts Tracked",  summary["total_parts_tracked"])
                    r2.metric("🔴 Shortages",   summary["shortage_count"])
                    r3.metric("📦 Excess",       summary["excess_count"])
                    r4.metric("⏰ Late Receipts", summary["late_receipt_count"])

                    st.info("Go to the **📋 Saved Scenarios** or **📊 Compare** tab to explore further.")

                except Exception as e:
                    st.error(f"Failed to create scenario: {e}")


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 2 — Saved Scenarios
# ═══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.subheader("📋 Saved Scenarios")

    scenarios = load_scenarios()

    if not scenarios:
        st.info("No scenarios created yet. Go to the **➕ Create Scenario** tab to get started.")
    else:
        # Summary table of all scenarios
        rows = []
        for s in scenarios:
            p = s["params"]
            rows.append({
                "ID":            s["scenario_id"],
                "Name":          s["name"],
                "Description":   s.get("description", ""),
                "Demand Δ":      f"{'+' if p['demand_change_pct'] >= 0 else ''}{p['demand_change_pct']}%",
                "Supply Delay":  f"{p['supply_delay_days']}d",
                "OnHand Adj.":   f"{'+' if p['onhand_adjustment'] >= 0 else ''}{p['onhand_adjustment']:,.0f}",
                "Lead Factor":   f"{p['lead_time_factor']}x",
                "Shortages":     s["summary"]["shortage_count"],
                "Late Receipts": s["summary"]["late_receipt_count"],
                "Created":       s.get("created_at", ""),
            })

        sc_df = pd.DataFrame(rows)

        def color_shortages(val):
            if isinstance(val, int) and val > 0:
                return "background-color: #f8d7da; color: #721c24; font-weight: bold"
            elif isinstance(val, int) and val == 0:
                return "background-color: #d4edda; color: #155724"
            return ""

        styled = sc_df.style.applymap(color_shortages, subset=["Shortages", "Late Receipts"])
        st.dataframe(styled, use_container_width=True, hide_index=True)

        st.markdown("---")

        # Drill into a scenario
        st.subheader("🔍 Scenario Detail")
        sc_options = {f"{s['name']} ({s['scenario_id']})": s["scenario_id"] for s in scenarios}
        selected_label = st.selectbox("Select scenario to inspect", list(sc_options.keys()))
        selected_id    = sc_options[selected_label]

        try:
            detail = get(f"/scenarios/{selected_id}")
            balances = detail.get("results", {}).get("part_balances", [])
            exceptions = detail.get("results", {}).get("exceptions", [])

            if balances:
                st.markdown("**Part Balances under this Scenario:**")
                bal_df = pd.DataFrame(balances)
                col_map = {
                    "part_name": "Part", "site_name": "Site",
                    "on_hand": "On Hand", "scheduled_receipts": "Receipts",
                    "total_supply": "Total Supply", "total_demand": "Total Demand",
                    "net_position": "Net Position", "fill_rate_pct": "Fill Rate %",
                    "status": "Status",
                }
                bal_df = bal_df.rename(columns=col_map)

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

            if exceptions:
                with st.expander(f"🚨 {len(exceptions)} Exception(s) in this scenario"):
                    exc_df = pd.DataFrame(exceptions)[["exception_type", "severity", "part_name", "site_name", "net_position", "action"]]
                    exc_df.columns = ["Type", "Severity", "Part", "Site", "Net Position", "Action"]
                    st.dataframe(exc_df, use_container_width=True, hide_index=True)

        except Exception as e:
            st.error(f"Could not load scenario details: {e}")

        st.markdown("---")

        # Delete scenario
        st.subheader("🗑️ Delete Scenario")
        del_options = {f"{s['name']} ({s['scenario_id']})": s["scenario_id"] for s in scenarios}
        del_label   = st.selectbox("Select scenario to delete", list(del_options.keys()), key="del_select")
        del_id      = del_options[del_label]

        if st.button("Delete Scenario", type="primary"):
            try:
                delete(f"/scenarios/{del_id}")
                st.success("✅ Scenario deleted.")
                st.rerun()
            except Exception as e:
                st.error(f"Delete failed: {e}")


# ═══════════════════════════════════════════════════════════════════════════════
# TAB 3 — Compare
# ═══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.subheader("📊 Compare Scenarios vs Base Plan")

    scenarios = load_scenarios()

    if not scenarios:
        st.info("Create at least one scenario first to compare.")
    else:
        sc_options = {f"{s['name']} ({s['scenario_id']})": s["scenario_id"] for s in scenarios}

        c1, c2 = st.columns(2)
        with c1:
            sc_a_label = st.selectbox("Select Scenario", list(sc_options.keys()), key="cmp_a")
            sc_a_id    = sc_options[sc_a_label]
        with c2:
            compare_against = st.radio(
                "Compare Against",
                ["Base Plan", "Another Scenario"],
                horizontal=True,
            )
            sc_b_id = None
            if compare_against == "Another Scenario":
                other_options = {k: v for k, v in sc_options.items() if v != sc_a_id}
                if other_options:
                    sc_b_label = st.selectbox("Select Second Scenario", list(other_options.keys()), key="cmp_b")
                    sc_b_id    = other_options[sc_b_label]
                else:
                    st.warning("Need at least 2 scenarios to compare against each other.")

        if st.button("🔍 Run Comparison", type="primary", use_container_width=True):
            with st.spinner("Comparing..."):
                try:
                    url = f"/scenarios/compare/{sc_a_id}"
                    if sc_b_id:
                        url += f"?vs={sc_b_id}"
                    cmp = get(url)

                    label_base = cmp["label_base"]
                    label_sc   = cmp["label_scenario"]
                    sum_base   = cmp["summary_base"]
                    sum_sc     = cmp["summary_scenario"]
                    delta      = cmp["summary_delta"]
                    comparison = cmp["comparison"]

                    # ── KPI Comparison Cards ───────────────────────────────
                    st.markdown("---")
                    st.subheader("📌 KPI Comparison")

                    hdr1, hdr2, hdr3 = st.columns(3)
                    hdr1.markdown(f"**Metric**")
                    hdr2.markdown(f"**{label_base}**")
                    hdr3.markdown(f"**{label_sc}**")

                    metrics = [
                        ("🔴 Shortages",     "shortage_count",     "inverse"),
                        ("📦 Excess Stock",  "excess_count",       "normal"),
                        ("⏰ Late Receipts", "late_receipt_count", "inverse"),
                        ("⚠️ Total Exceptions", "total_exceptions", "inverse"),
                    ]

                    for label, key, dcolor in metrics:
                        m1, m2, m3 = st.columns(3)
                        m1.write(label)
                        m2.metric("", sum_base.get(key, 0))
                        val_sc  = sum_sc.get(key, 0)
                        val_delta = val_sc - sum_base.get(key, 0)
                        m3.metric("", val_sc,
                                  delta=f"{'+' if val_delta >= 0 else ''}{val_delta}",
                                  delta_color=dcolor if val_delta != 0 else "off")

                    st.markdown("---")

                    # ── Side-by-Side Net Position Chart ───────────────────
                    st.subheader(f"📊 Net Position: {label_base} vs {label_sc}")

                    if comparison:
                        cmp_df = pd.DataFrame(comparison)
                        cmp_df["label"] = cmp_df["part_name"] + " @ " + cmp_df["site_name"]

                        net_base_col = f"net_{label_base}"
                        net_sc_col   = f"net_{label_sc}"

                        fig = go.Figure()
                        fig.add_trace(go.Bar(
                            name=label_base,
                            x=cmp_df["label"],
                            y=cmp_df[net_base_col],
                            marker_color="#1565C0",
                            opacity=0.8,
                        ))
                        fig.add_trace(go.Bar(
                            name=label_sc,
                            x=cmp_df["label"],
                            y=cmp_df[net_sc_col],
                            marker_color="#FF6F00",
                            opacity=0.8,
                        ))
                        fig.add_hline(y=0, line_dash="dash", line_color="red")
                        fig.update_layout(
                            barmode="group",
                            title=dict(text=f"Net Position Comparison", font=dict(color="black", size=16)),
                            xaxis=dict(
                                title=dict(text="Part @ Site", font=dict(color="black", size=13)),
                                tickfont=dict(color="black", size=10),
                                tickangle=-35,
                            ),
                            yaxis=dict(
                                title=dict(text="Net Qty (Supply - Demand)", font=dict(color="black", size=13)),
                                tickfont=dict(color="black", size=11),
                            ),
                            legend=dict(font=dict(color="black")),
                            height=430,
                            plot_bgcolor="white",
                            paper_bgcolor="white",
                        )
                        st.plotly_chart(fig, use_container_width=True)

                        # ── Delta Chart ───────────────────────────────────
                        st.subheader(f"📉 Delta (Scenario minus Base) per Part")
                        cmp_df_sorted = cmp_df.sort_values("delta")
                        delta_colors  = ["#d32f2f" if v < 0 else "#388e3c" for v in cmp_df_sorted["delta"]]

                        fig2 = go.Figure(go.Bar(
                            x=cmp_df_sorted["label"],
                            y=cmp_df_sorted["delta"],
                            marker_color=delta_colors,
                            text=cmp_df_sorted["delta"].apply(lambda x: f"{x:+,.0f}"),
                            textposition="outside",
                            textfont=dict(color="black"),
                        ))
                        fig2.add_hline(y=0, line_dash="dash", line_color="black")
                        fig2.update_layout(
                            title=dict(text=f"Net Position Delta ({label_sc} − {label_base})", font=dict(color="black", size=16)),
                            xaxis=dict(
                                title=dict(text="Part @ Site", font=dict(color="black", size=13)),
                                tickfont=dict(color="black", size=10),
                                tickangle=-35,
                            ),
                            yaxis=dict(
                                title=dict(text="Delta (units)", font=dict(color="black", size=13)),
                                tickfont=dict(color="black", size=11),
                            ),
                            height=380,
                            plot_bgcolor="white",
                            paper_bgcolor="white",
                        )
                        st.plotly_chart(fig2, use_container_width=True)

                        # ── Comparison Table ──────────────────────────────
                        st.markdown("---")
                        st.subheader("📋 Detailed Comparison Table")

                        def color_delta(val):
                            if isinstance(val, (int, float)):
                                if val < 0:
                                    return "color: #721c24; font-weight: bold"
                                elif val > 0:
                                    return "color: #155724; font-weight: bold"
                            return ""

                        styled_cmp = cmp_df.drop(columns=["label"]).style.applymap(
                            color_delta, subset=["delta"]
                        )
                        st.dataframe(styled_cmp, use_container_width=True, hide_index=True)
                        st.caption("🔴 Negative delta = scenario is worse  |  🟢 Positive delta = scenario is better")

                except Exception as e:
                    st.error(f"Comparison failed: {e}")