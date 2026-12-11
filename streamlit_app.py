
import streamlit as st
import pandas as pd

st.set_page_config(
    page_title="ORION AI | Data Science Platform",
    page_icon="🔷",
    layout="wide"
)

st.markdown("""
<style>
.stApp { background:#0b0b18; color:#f1f1ff; }
[data-testid="stSidebar"] { background:#111126; }
h1,h2,h3 { color:#a78bfa !important; }
div[data-testid="stMetric"] {
    background:#17172e;
    border:1px solid #34345c;
    padding:18px;
    border-radius:12px;
}
</style>
""", unsafe_allow_html=True)

st.sidebar.title("🔷 ORION AI")
st.sidebar.caption("Enterprise Data Science Platform")
page = st.sidebar.radio(
    "NAVIGATION",
    ["Overview", "Data Management", "Analytics",
     "AI Models", "Reports", "About"]
)

st.title("🔷 ORION AI")
st.caption("Intelligent Enterprise Data Science & AI Platform")

st.info(
    "DEMO MODE | Public demonstration. "
    "Backend integration is currently pending."
)

if page == "Overview":
    st.header("Platform Overview")

    a, b, c, d = st.columns(4)
    a.metric("Datasets", "Demo")
    b.metric("AI Models", "Demo")
    c.metric("Analytics", "Available")
    d.metric("Backend", "Pending")

    st.divider()
    st.subheader("Platform Modules")

    x, y = st.columns(2)
    with x:
        st.markdown("### 📁 Data Management")
        st.write("CSV dataset management module.")
        st.markdown("### 📊 Analytics")
        st.write("Exploratory data analysis module.")
    with y:
        st.markdown("### 🤖 AI Models")
        st.write("Machine learning model management.")
        st.markdown("### 📄 Reports")
        st.write("Data analysis and reporting module.")

    st.success("ORION AI Demo Interface is running.")

elif page == "Data Management":
    st.header("Data Management")
    st.write("Try uploading a CSV file in this demo.")
    file = st.file_uploader("Choose CSV", type=["csv"])
    if file:
        df = pd.read_csv(file)
        st.success("CSV loaded successfully.")
        st.write("Dataset preview")
        st.dataframe(df.head(20), use_container_width=True)
        st.metric("Rows", len(df))
        st.metric("Columns", len(df.columns))

elif page == "Analytics":
    st.header("Exploratory Data Analysis")
    file = st.file_uploader(
        "Upload CSV for demo analysis",
        type=["csv"],
        key="analytics_file"
    )
    if file:
        df = pd.read_csv(file)
        st.subheader("Dataset Information")
        st.write(df.describe(include="all"))
        st.subheader("Missing Values")
        st.write(df.isnull().sum())
        numeric = df.select_dtypes(include="number")
        if not numeric.empty:
            st.subheader("Correlation")
            st.dataframe(numeric.corr())

elif page == "AI Models":
    st.header("AI Models")
    st.info("Model training requires the FastAPI backend.")
    st.write("Planned modules:")
    st.write("- Classification")
    st.write("- Regression")
    st.write("- Model evaluation")
    st.write("- Predictions")

elif page == "Reports":
    st.header("Reports")
    st.info("Report generation through the backend is pending.")
    st.write("You can export a demo CSV after uploading data in Data Management.")

elif page == "About":
    st.header("About ORION AI")
    st.write(
        "ORION AI is an Intelligent Enterprise Data Science "
        "and AI Platform project."
    )
    st.write("Frontend: Streamlit")
    st.write("Backend: FastAPI (integration pending)")
    st.write("Project repository: GitHub")
    st.caption("Version 1.0 | Public Demo")
    
st.sidebar.divider()
st.sidebar.caption("ORION AI | Demo Version 1.0")

