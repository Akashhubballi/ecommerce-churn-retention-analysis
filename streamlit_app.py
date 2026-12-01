
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path

# ---------------- PAGE CONFIG ----------------

st.set_page_config(
    page_title="E-Commerce Analytics Dashboard",
    page_icon="📊",
    layout="wide"
)

# ---------------- STYLING ----------------

st.title("E-Commerce Customer Analytics")
st.markdown(
    "### Customer Retention | Churn Analysis | RFM Segmentation"
)
st.markdown(
    "An interactive analytics dashboard built using "
    "Python, Pandas, NumPy and Plotly."
)

st.divider()

# ---------------- DATA PATHS ----------------

BASE_DIR = Path(__file__).resolve().parent

DATA_DIRS = [
    BASE_DIR / "data" / "processed",
    BASE_DIR / "data" / "powerbi_exports"
]

# ---------------- LOAD DATASETS ----------------

@st.cache_data
def load_datasets():
    datasets = {}

    for folder in DATA_DIRS:
        if folder.exists():
            for file in folder.glob("*.csv"):
                try:
                    datasets[file.stem] = pd.read_csv(file)
                except Exception:
                    pass

    return datasets


datasets = load_datasets()

# ---------------- SIDEBAR ----------------

st.sidebar.title("Dashboard Navigation")

page = st.sidebar.radio(
    "Select Section",
    [
        "Overview",
        "Dataset Explorer",
        "Customer Analysis",
        "Data Insights"
    ]
)

if not datasets:
    st.warning(
        "No CSV datasets found. Please check that your "
        "processed CSV files are available in data/processed "
        "or data/powerbi_exports."
    )
    st.stop()

selected_name = st.sidebar.selectbox(
    "Select Dataset",
    list(datasets.keys())
)

df = datasets[selected_name]

# ---------------- OVERVIEW ----------------

if page == "Overview":

    st.header("Project Overview")

    st.write(
        "This project analyzes e-commerce customer behaviour "
        "to understand purchasing patterns, retention, "
        "customer segmentation and churn."
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Records", f"{len(df):,}")
    col2.metric("Total Columns", len(df.columns))
    col3.metric(
        "Numeric Columns",
        len(df.select_dtypes(include=np.number).columns)
    )
    col4.metric(
        "Missing Values",
        f"{df.isnull().sum().sum():,}"
    )

    st.subheader("Dataset Preview")
    st.dataframe(df.head(10), use_container_width=True)

    st.subheader("Dataset Information")

    info = pd.DataFrame({
        "Column": df.columns,
        "Data Type": df.dtypes.astype(str).values,
        "Missing Values": df.isnull().sum().values
    })

    st.dataframe(info, use_container_width=True)

# ---------------- DATASET EXPLORER ----------------

elif page == "Dataset Explorer":

    st.header("Dataset Explorer")

    st.write("Explore the selected analytical dataset.")

    st.dataframe(df, use_container_width=True)

    st.subheader("Missing Value Analysis")

    missing = df.isnull().sum()
    missing = missing[missing > 0]

    if not missing.empty:
        missing_df = missing.reset_index()
        missing_df.columns = ["Column", "Missing Values"]

        fig = px.bar(
            missing_df,
            x="Column",
            y="Missing Values",
            title="Missing Values by Column"
        )

        st.plotly_chart(fig, use_container_width=True)
    else:
        st.success("No missing values found in this dataset.")

    st.download_button(
        "Download Selected Dataset",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name=f"{selected_name}.csv",
        mime="text/csv"
    )

# ---------------- CUSTOMER ANALYSIS ----------------

elif page == "Customer Analysis":

    st.header("Customer Analysis")

    numeric_cols = df.select_dtypes(
        include=np.number
    ).columns.tolist()

    if numeric_cols:
        selected_column = st.selectbox(
            "Select a numeric metric",
            numeric_cols
        )

        col1, col2 = st.columns(2)

        col1.metric(
            "Average",
            f"{df[selected_column].mean():,.2f}"
        )

        col2.metric(
            "Maximum",
            f"{df[selected_column].max():,.2f}"
        )

        fig = px.histogram(
            df,
            x=selected_column,
            title=f"Distribution of {selected_column}"
        )

        st.plotly_chart(fig, use_container_width=True)

    else:
        st.info("No numeric columns available in this dataset.")

    categorical_cols = df.select_dtypes(
        include=["object", "category"]
    ).columns.tolist()

    if categorical_cols:
        st.subheader("Category Analysis")

        selected_category = st.selectbox(
            "Select a category",
            categorical_cols
        )

        category_counts = (
            df[selected_category]
            .value_counts()
            .head(15)
            .reset_index()
        )

        category_counts.columns = [
            "Category",
            "Count"
        ]

        fig = px.bar(
            category_counts,
            x="Category",
            y="Count",
            title=f"Distribution by {selected_category}"
        )

        st.plotly_chart(fig, use_container_width=True)

# ---------------- DATA INSIGHTS ----------------

elif page == "Data Insights":

    st.header("Data Insights")

    st.subheader("Numerical Summary")

    st.dataframe(
        df.describe().T,
        use_container_width=True
    )

    st.subheader("Correlation Analysis")

    numeric_df = df.select_dtypes(include=np.number)

    if numeric_df.shape[1] >= 2:

        correlation = numeric_df.corr()

        fig = px.imshow(
            correlation,
            text_auto=True,
            aspect="auto",
            title="Correlation Heatmap"
        )

        st.plotly_chart(fig, use_container_width=True)

    else:
        st.info(
            "At least two numeric columns are required "
            "for correlation analysis."
        )

# ---------------- FOOTER ----------------

st.divider()

st.caption(
    "E-Commerce Customer Retention & Churn Analysis | "
    "Built with Python, Pandas, NumPy, Streamlit and Plotly"
)
