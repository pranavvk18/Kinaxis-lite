import streamlit as st
import pandas as pd
import httpx
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), "../.."))
from frontend.api_client import fetch_table, delete_record, upload_table_csv, post, patch, BASE_URL

st.set_page_config(page_title="Data Model Manager", page_icon="🗄️", layout="wide")
st.title("🗄️ Data Model Manager")
st.caption("View, add, edit, and delete records in each master data table.")

# ── Table definitions: which column is the PK ──────────────────────────────
TABLE_CONFIG = {
    "Part Type": {
        "pk": "type_id",
        "post_endpoint": "/part-types/",
        "patch_endpoint": lambda pk: f"/part-types/{pk}",
        "fields": [
            {"key": "type_id",   "label": "Type ID",   "required": True},
            {"key": "type_name", "label": "Type Name",  "required": True},
            {"key": "category",  "label": "Category",   "required": False},
        ],
    },
    "Part": {
        "pk": "part_id",
        "post_endpoint": "/parts/",
        "patch_endpoint": lambda pk: f"/parts/{pk}",
        "fields": [
            {"key": "part_id",      "label": "Part ID",      "required": True},
            {"key": "name",         "label": "Name",          "required": True},
            {"key": "description",  "label": "Description",   "required": False},
            {"key": "uom",          "label": "UOM",           "required": True},
            {"key": "lead_time",    "label": "Lead Time (days)", "required": True, "type": "int"},
            {"key": "part_type_id", "label": "Part Type ID",  "required": True},
        ],
    },
    "Site": {
        "pk": "site_id",
        "post_endpoint": "/sites/",
        "patch_endpoint": lambda pk: f"/sites/{pk}",
        "fields": [
            {"key": "site_id",   "label": "Site ID",   "required": True},
            {"key": "site_name", "label": "Site Name",  "required": True},
            {"key": "region",    "label": "Region",     "required": False},
            {"key": "site_type", "label": "Site Type",  "required": True},
        ],
    },
    "Supplier": {
        "pk": "supplier_id",
        "post_endpoint": "/suppliers/",
        "patch_endpoint": lambda pk: f"/suppliers/{pk}",
        "fields": [
            {"key": "supplier_id",       "label": "Supplier ID",        "required": True},
            {"key": "name",              "label": "Name",                "required": True},
            {"key": "lead_time",         "label": "Lead Time (days)",    "required": True, "type": "int"},
            {"key": "reliability_score", "label": "Reliability Score %", "required": True, "type": "float"},
            {"key": "contact_email",     "label": "Contact Email",       "required": False},
            {"key": "country",           "label": "Country",             "required": False},
        ],
    },
    "On Hand": {
        "pk": "id",
        "post_endpoint": "/on-hand/",
        "patch_endpoint": lambda pk: f"/on-hand/{pk}",
        "fields": [
            {"key": "part_id",  "label": "Part ID",  "required": True},
            {"key": "site_id",  "label": "Site ID",  "required": True},
            {"key": "quantity", "label": "Quantity",  "required": True, "type": "float"},
        ],
    },
    "Scheduled Receipt": {
        "pk": "id",
        "post_endpoint": "/scheduled-receipts/",
        "patch_endpoint": lambda pk: f"/scheduled-receipts/{pk}",
        "fields": [
            {"key": "part_id",       "label": "Part ID",       "required": True},
            {"key": "supplier_id",   "label": "Supplier ID",   "required": True},
            {"key": "site_id",       "label": "Site ID",       "required": True},
            {"key": "quantity",      "label": "Quantity",      "required": True, "type": "float"},
            {"key": "expected_date", "label": "Expected Date (YYYY-MM-DD)", "required": True},
            {"key": "status",        "label": "Status",        "required": True},
        ],
    },
    "Demand Order": {
        "pk": "order_id",
        "post_endpoint": "/demand-orders/",
        "patch_endpoint": lambda pk: f"/demand-orders/{pk}",
        "fields": [
            {"key": "order_id",          "label": "Order ID",           "required": True},
            {"key": "part_id",           "label": "Part ID",            "required": True},
            {"key": "site_id",           "label": "Site ID",            "required": True},
            {"key": "customer",          "label": "Customer",           "required": True},
            {"key": "quantity_required", "label": "Quantity Required",  "required": True, "type": "float"},
            {"key": "due_date",          "label": "Due Date (YYYY-MM-DD)", "required": True},
            {"key": "status",            "label": "Status",             "required": True},
        ],
    },
}

# ── Sidebar: table selector ─────────────────────────────────────────────────
with st.sidebar:
    st.header("📋 Select Table")
    selected_table = st.selectbox("Table", list(TABLE_CONFIG.keys()))
    st.markdown("---")
    st.subheader("📤 Upload CSV")
    uploaded_file = st.file_uploader(f"Upload {selected_table} CSV", type=["csv"])
    if uploaded_file:
        if st.button("Import CSV"):
            try:
                result = upload_table_csv(selected_table, uploaded_file.read(), uploaded_file.name)
                st.success(f"✅ Inserted: {result.get('inserted', '?')} | Skipped: {result.get('skipped', 0)}")
                st.rerun()
            except Exception as e:
                st.error(f"Upload failed: {e}")


cfg = TABLE_CONFIG[selected_table]
pk_field = cfg["pk"]

# ── Load data ───────────────────────────────────────────────────────────────
st.subheader(f"📊 {selected_table} Records")
try:
    records = fetch_table(selected_table)
    df = pd.DataFrame(records)
except Exception as e:
    st.error(f"Could not load data from API: {e}")
    st.info("Make sure the FastAPI backend is running on http://localhost:8000")
    st.stop()

if df.empty:
    st.info("No records found. Add some below or upload a CSV.")
else:
    # Colour-code status column if present
    def highlight_status(val):
        colors = {
            "Open": "background-color: #d4edda; color: #155724",
            "Fulfilled": "background-color: #cce5ff; color: #004085",
            "Cancelled": "background-color: #f8d7da; color: #721c24",
            "Confirmed": "background-color: #d4edda; color: #155724",
            "Pending": "background-color: #fff3cd; color: #856404",
            "Late": "background-color: #f8d7da; color: #721c24",
        }
        return colors.get(val, "")

    styled = df.style
    if "status" in df.columns:
        styled = styled.applymap(highlight_status, subset=["status"])

    st.dataframe(styled, use_container_width=True, hide_index=True)
    st.caption(f"Total records: {len(df)}")

st.markdown("---")

# ── Add new record ──────────────────────────────────────────────────────────
with st.expander(f"➕ Add New {selected_table} Record"):
    with st.form(f"add_form_{selected_table}"):
        field_values = {}
        cols = st.columns(2)
        for i, field in enumerate(cfg["fields"]):
            col = cols[i % 2]
            field_type = field.get("type", "str")
            if field_type == "int":
                field_values[field["key"]] = col.number_input(field["label"], min_value=0, step=1, value=0)
            elif field_type == "float":
                field_values[field["key"]] = col.number_input(field["label"], min_value=0.0, step=0.1, value=0.0)
            else:
                field_values[field["key"]] = col.text_input(field["label"])

        submitted = st.form_submit_button("Add Record")
        if submitted:
            # Validate required fields
            missing = [f["label"] for f in cfg["fields"] if f["required"] and not str(field_values.get(f["key"], "")).strip()]
            if missing:
                st.error(f"Required fields missing: {', '.join(missing)}")
            else:
                # Clean empty optional fields
                payload = {k: v for k, v in field_values.items() if v != "" and v is not None}
                try:
                    post(cfg["post_endpoint"], payload)
                    st.success("✅ Record added successfully!")
                    st.rerun()
                except httpx.HTTPStatusError as e:
                    st.error(f"Error: {e.response.json().get('detail', str(e))}")

# ── Delete record ───────────────────────────────────────────────────────────
with st.expander(f"🗑️ Delete {selected_table} Record"):
    if not df.empty:
        pk_options = df[pk_field].astype(str).tolist()
        selected_pk = st.selectbox(f"Select {pk_field} to delete", pk_options)
        if st.button("Delete Record", type="primary"):
            try:
                delete_record(selected_table, selected_pk)
                st.success(f"✅ Deleted record: {selected_pk}")
                st.rerun()
            except Exception as e:
                st.error(f"Delete failed: {e}")
    else:
        st.info("No records to delete.")