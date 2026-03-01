import streamlit as st

st.set_page_config(
    page_title="Kinaxis Lite",
    page_icon="🔗",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("🔗 Kinaxis Lite — Supply Chain Planning")
st.markdown("---")

col1, col2, col3 = st.columns(3)
with col1:
    st.info("📦 **Data Model Manager**\nView and manage all master data tables.")
with col2:
    st.info("📊 **Inventory Position** *(Month 2)*\nTime-phased inventory view across parts & sites.")
with col3:
    st.info("⚖️ **Supply vs Demand** *(Month 2)*\nException-based planning engine.")

col4, col5 = st.columns(2)
with col4:
    st.info("📈 **Demand Forecasting** *(Month 3)*\nHistorical demand → future forecast using Prophet.")
with col5:
    st.info("🔀 **Scenario Planning** *(Month 3)*\nClone and compare what-if planning scenarios.")

st.markdown("---")
st.caption("Use the sidebar to navigate between modules.")