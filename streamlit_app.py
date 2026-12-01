
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="E-Commerce Analytics Dashboard",
    page_icon="📊",
    layout="wide"
)

# ==================================================
# DATA LOADING
# ==================================================

BASE_DIR = Path(__file__).resolve().parent

PROCESSED_DIR = BASE_DIR / "data" / "processed"
POWERBI_DIR = BASE_DIR / "data" / "powerbi_exports"


@st.cache_data
def load_data():
    datasets = {}

    for folder in [PROCESSED_DIR, POWERBI_DIR]:
        if folder.exists():
            for file in folder.glob("*.csv"):
                try:
                    datasets[file.stem] = pd.read_csv(file)
                except Exception as e:
                    st.warning(f"Could not load {file.name}: {e}")

    return datasets


datasets = load_data()


def get_data(name):
    return datasets.get(name)


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def find_column(df, candidates):
    if df is None:
        return None

    lookup = {str(c).lower(): c for c in df.columns}

    for candidate in candidates:
        if candidate.lower() in lookup:
            return lookup[candidate.lower()]

    return None


def show_bar_chart(df, x_candidates, y_candidates, title):

    if df is None or df.empty:
        st.info(f"No data available for {title}.")
        return

    x_col = find_column(df, x_candidates)
    y_col = find_column(df, y_candidates)

    if x_col and y_col:

        chart_df = df.copy()

        chart_df[y_col] = pd.to_numeric(
            chart_df[y_col],
            errors="coerce"
        )

        chart_df = chart_df.dropna(subset=[y_col])

        if not chart_df.empty:

            chart_df = chart_df.sort_values(
                y_col,
                ascending=False
            )

            fig = px.bar(
                chart_df,
                x=x_col,
                y=y_col,
                title=title,
                template="plotly_dark",
                color=y_col,
                color_continuous_scale="Blues"
            )

            fig.update_layout(
                xaxis_title=x_col.replace("_", " ").title(),
                yaxis_title=y_col.replace("_", " ").title(),
                coloraxis_showscale=False
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

            return

    st.warning(f"Required columns not found for {title}.")
    st.dataframe(df, use_container_width=True)


# ==================================================
# SIDEBAR NAVIGATION
# ==================================================

st.sidebar.title("📊 E-Commerce Analytics")

page = st.sidebar.radio(
    "Navigation",
    [
        "Executive Overview",
        "Customer Churn",
        "Cohort Retention",
        "RFM Segmentation",
        "Delivery Analysis",
        "Dataset Explorer"
    ]
)


# ==================================================
# DATA VALIDATION
# ==================================================

if not datasets:
    st.error("No CSV datasets found. Check your data folders.")
    st.stop()


# ==================================================
# HEADER
# ==================================================

st.title("📊 E-Commerce Customer Retention & Churn Analysis")

st.markdown(
    "Interactive business intelligence dashboard "
    "for customer behavior, retention and churn."
)

st.success(f"Successfully loaded {len(datasets)} datasets.")


# ==================================================
# 1. EXECUTIVE OVERVIEW
# ==================================================

if page == "Executive Overview":

    st.header("Executive Overview")

    st.markdown("### Key Business Performance Indicators")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Total Orders", "96,470")
    col2.metric("Unique Customers", "93,350")
    col3.metric("Total Revenue", "R$ 15.42M")
    col4.metric("Repeat Purchase Rate", "3.0%")

    st.markdown("---")

    st.subheader("Business Performance")

    left, right = st.columns(2)

    with left:

        monthly = get_data("eda_monthly_trends")

        show_bar_chart(
            monthly,
            ["order_month", "month", "purchase_month", "year_month"],
            ["revenue", "total_revenue"],
            "Monthly Revenue Trend"
        )

    with right:

        category = get_data("eda_category_performance")

        show_bar_chart(
            category,
            ["product_category_name_english"],
            ["product_revenue"],
            "Revenue by Product Category"
        )

    st.markdown("---")

    st.subheader("Key Business Insights")

    col1, col2 = st.columns(2)

    with col1:

        st.info(
            "**Customer Retention:** Repeat purchase rate is 3.0%, "
            "indicating an opportunity to improve repeat purchases."
        )

        st.info(
            "**Customer Lifecycle:** Mature cohorts show "
            "a churn rate of 98.39%."
        )

    with col2:

        st.info(
            "**Delivery Performance:** Late delivery rate is 6.77%."
        )

        st.info(
            "**Customer Experience:** Delivery delay and review "
            "score correlation is -0.2674."
        )


# ==================================================
# 2. CUSTOMER CHURN
# ==================================================

elif page == "Customer Churn":

    st.header("Customer Churn Analysis")

    st.markdown(
        "Explore churn patterns across customer lifecycle, "
        "first-order category and review behavior."
    )

    churn = get_data("churn_status_summary")
    category_churn = get_data("churn_by_first_category")
    review_churn = get_data("churn_by_first_review")

    col1, col2 = st.columns(2)

    with col1:

        show_bar_chart(
            churn,
            ["churn_status", "lifecycle_stage", "status", "customer_status"],
            ["customers", "customer_count", "count"],
            "Customer Churn Status"
        )

    with col2:

        show_bar_chart(
            category_churn,
            ["first_order_category", "product_category_name_english"],
            ["churn_rate_pct"],
            "Churn Rate by First Order Category"
        )

    st.markdown("---")

    st.subheader("Churn by Customer Review")

    show_bar_chart(
        review_churn,
        [
            "first_order_review",
            "first_review_score",
            "review_score",
            "review_category"
        ],
        ["churn_rate_pct"],
        "Churn Rate by First Review"
    )


# ==================================================
# 3. COHORT RETENTION
# ==================================================

elif page == "Cohort Retention":

    st.header("Cohort Retention Analysis")

    st.markdown(
        "Understand how customer retention changes "
        "across acquisition cohorts."
    )

    retention = get_data("cohort_retention_long")
    matrix = get_data("cohort_retention_matrix_pct")

    if retention is not None and not retention.empty:

        cohort_col = find_column(
            retention,
            ["cohort_month", "cohort", "order_month"]
        )

        period_col = find_column(
            retention,
            ["period_number", "cohort_index", "month_number"]
        )

        rate_col = find_column(
            retention,
            ["retention_rate_pct", "retention_pct", "retention_rate"]
        )

        if cohort_col and period_col and rate_col:

            chart_data = retention.copy()

            chart_data[rate_col] = pd.to_numeric(
                chart_data[rate_col],
                errors="coerce"
            )

            chart_data[period_col] = pd.to_numeric(
                chart_data[period_col],
                errors="coerce"
            )

            pivot = chart_data.pivot_table(
                index=cohort_col,
                columns=period_col,
                values=rate_col,
                aggfunc="mean"
            )

            fig = px.imshow(
                pivot,
                text_auto=".1f",
                aspect="auto",
                color_continuous_scale="Blues",
                title="Customer Cohort Retention Heatmap"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        else:

            st.warning(
                "Could not identify the cohort retention columns."
            )

            st.dataframe(
                retention,
                use_container_width=True
            )

    elif matrix is not None:

        st.subheader("Cohort Retention Matrix")

        st.dataframe(
            matrix,
            use_container_width=True
        )

    else:

        st.warning("Cohort retention dataset is unavailable.")


# ==================================================
# 4. RFM SEGMENTATION
# ==================================================

elif page == "RFM Segmentation":

    st.header("RFM Customer Segmentation")

    st.markdown(
        "Analyze customers based on Recency, Frequency "
        "and Monetary value."
    )

    rfm = get_data("customer_rfm_segments")
    summary = get_data("rfm_segment_summary")

    if summary is not None and not summary.empty:

        segment_col = find_column(
            summary,
            ["segment", "rfm_segment", "customer_segment"]
        )

        count_col = find_column(
            summary,
            ["customers", "customer_count", "count"]
        )

        if segment_col and count_col:

            fig = px.pie(
                summary,
                names=segment_col,
                values=count_col,
                hole=0.4,
                title="Customer Distribution by RFM Segment",
                template="plotly_dark"
            )

            st.plotly_chart(
                fig,
                use_container_width=True
            )

        st.subheader("RFM Segment Summary")

        st.dataframe(
            summary,
            use_container_width=True
        )

    if rfm is not None:

        st.subheader("Customer RFM Records")

        st.write(f"Total customers: {len(rfm):,}")

        st.dataframe(
            rfm.head(100),
            use_container_width=True
        )

    if summary is None and rfm is None:

        st.warning("RFM datasets are unavailable.")


# ==================================================
# 5. DELIVERY ANALYSIS
# ==================================================

elif page == "Delivery Analysis":

    st.header("Delivery Performance Analysis")

    st.markdown(
        "Explore delivery delays and their relationship "
        "with customer reviews."
    )

    col1, col2 = st.columns(2)

    with col1:
        st.metric("Late Delivery Rate", "6.77%")

    with col2:
        st.metric("Delay / Review Correlation", "-0.2674")

    st.markdown("---")

    delivery = get_data("delivery_delay_review_summary")

    show_bar_chart(
        delivery,
        ["delay_bucket", "delivery_delay_bucket", "delay_category"],
        ["orders", "order_count", "avg_review_score"],
        "Delivery Delay and Review Summary"
    )


# ==================================================
# 6. DATASET EXPLORER
# ==================================================

elif page == "Dataset Explorer":

    st.header("Dataset Explorer")

    selected_dataset = st.selectbox(
        "Choose a dataset",
        sorted(datasets.keys())
    )

    df = datasets[selected_dataset]

    col1, col2, col3 = st.columns(3)

    col1.metric("Rows", f"{df.shape[0]:,}")
    col2.metric("Columns", f"{df.shape[1]:,}")

    col3.metric(
        "Missing Values",
        f"{df.isna().sum().sum():,}"
    )

    st.subheader("Data Preview")

    st.dataframe(
        df,
        use_container_width=True,
        height=400
    )

    st.subheader("Summary Statistics")

    st.dataframe(
        df.describe(include="all").transpose(),
        use_container_width=True
    )

    st.download_button(
        "Download Selected Dataset",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name=f"{selected_dataset}.csv",
        mime="text/csv"
    )


# ==================================================
# FOOTER
# ==================================================

st.markdown("---")

st.caption(
    "E-Commerce Customer Retention & Churn Analysis | "
    "Python • Pandas • Plotly • Streamlit"
)
