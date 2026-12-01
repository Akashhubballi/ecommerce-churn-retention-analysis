# E-Commerce Customer Retention & Churn Analysis

An end-to-end e-commerce analytics project using Python, SQL, Power BI and Streamlit to analyze customer purchasing behavior, retention, churn, RFM segmentation and delivery performance.

The project uses the Brazilian Olist e-commerce dataset to transform raw transaction data into actionable business insights through data cleaning, exploratory analysis, SQL analysis and interactive dashboards.

## 🚀 Interactive Streamlit Dashboard

The project includes an interactive Streamlit dashboard with six analytical sections:

1. **Executive Overview** – Business KPIs, revenue trends and key findings.
2. **Customer Churn** – Customer churn patterns by lifecycle, first-order category and review behavior.
3. **Cohort Retention** – Monthly customer retention analysis and cohort heatmap.
4. **RFM Segmentation** – Customer segmentation using Recency, Frequency and Monetary value.
5. **Delivery Analysis** – Delivery performance and customer review impact.
6. **Dataset Explorer** – Explore datasets, missing values and summary statistics.

**Run the dashboard locally:**

```bash
pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

The dashboard opens at `http://localhost:8501`.

**Live Dashboard:** Add your Streamlit deployment URL here after deployment.

## 🎯 Project Objectives

- Analyze customer purchasing and revenue trends.
- Understand repeat purchase behavior and customer churn.
- Perform monthly cohort retention analysis.
- Segment customers using RFM methodology.
- Evaluate delivery delays and their relationship with customer reviews.
- Build analytical datasets for Power BI.
- Present business insights through interactive dashboards.

## 🛠️ Technology Stack

| Category | Tools |
|---|---|
| Programming | Python |
| Data Analysis | Pandas, NumPy |
| Visualization | Matplotlib, Seaborn, Plotly |
| Database | MySQL 8.0 |
| Query Language | SQL |
| Business Intelligence | Power BI |
| Interactive Dashboard | Streamlit |
| Development | Jupyter Notebook, VS Code |
| Version Control | Git, GitHub |

## 📊 Key Business Findings

| Metric | Result |
|---|---:|
| Total Validated Delivered Orders | 96,470 |
| Unique Customers | 93,350 |
| Total Delivered Revenue | R$ 15.42M |
| Repeat Purchase Rate | 3.00% |
| Median Time to Second Order | 76.8 days |
| Mature Cohort Churn Rate | 98.39% |
| Late Delivery Rate | 6.77% |
| Delivery Delay / Review Correlation | -0.2674 |

### Key Insights

- The repeat purchase rate highlights an opportunity to improve customer retention.
- Cohort analysis identifies substantial long-term customer drop-off.
- RFM segmentation helps identify valuable customers and win-back opportunities.
- Longer delivery delays are associated with lower customer review scores.
- Delivery performance is an important factor to investigate when improving customer experience.

## 📁 Project Structure

```text
ecommerce-churn-retention-analysis/
│
├── data/
│   ├── raw/                         # Original Olist datasets
│   ├── processed/                   # Cleaned analytical datasets
│   └── powerbi_exports/             # Power BI star-schema exports
│
├── notebooks/
│   ├── 01_data_cleaning_and_validation.ipynb
│   ├── 02_exploratory_data_analysis.ipynb
│   ├── 03_cohort_rfm_churn_analysis.ipynb
│   └── 04_delivery_review_impact_analysis.ipynb
│
├── src/
│   ├── config.py
│   ├── download_data.py
│   ├── data_cleaning.py
│   ├── eda_analysis.py
│   ├── cohort_analysis.py
│   ├── rfm_segmentation.py
│   ├── churn_analysis.py
│   ├── delivery_review_analysis.py
│   ├── load_to_mysql.py
│   ├── verify_python_sql_consistency.py
│   ├── export_powerbi.py
│   └── run_all.py
│
├── sql/
│   ├── 01_schema_and_load.sql
│   ├── 02_business_eda_queries.sql
│   ├── 03_cohort_retention_mysql.sql
│   ├── 04_rfm_and_churn_mysql.sql
│   └── 05_delivery_review_mysql.sql
│
├── powerbi/
│   ├── dax_measures.dax
│   └── dashboard_design_guide.md
│
├── reports/
│   ├── figures/
│   └── executive_insights_report.md
│
├── docs/
│   ├── architecture.md
│   └── github_upload_guide.md
│
├── streamlit_app.py
├── requirements.txt
├── .gitignore
└── README.md
```

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone https://github.com/Akashhubballi/ecommerce-churn-retention-analysis.git
cd ecommerce-churn-retention-analysis
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Download the Dataset and Run the Analytics Pipeline

```bash
python -m src.download_data
python -m src.run_all
```

### 5. Launch the Streamlit Dashboard

```bash
python -m streamlit run streamlit_app.py
```

### 6. Power BI Dashboard

Use the CSV files in `data/powerbi_exports/` and follow `powerbi/dashboard_design_guide.md` to build the Power BI star-schema dashboard.

## 📈 Project Deliverables

- Data cleaning and validation pipeline.
- Exploratory data analysis.
- Customer cohort retention analysis.
- RFM customer segmentation.
- Customer churn analysis.
- Delivery and review impact analysis.
- MySQL business analysis queries.
- Power BI-ready star-schema exports.
- Interactive Streamlit dashboard.
- Executive insights report and visualizations.

## 👨‍💻 Author

**Akash Hubballi**

- GitHub: https://github.com/Akashhubballi
- LinkedIn: https://www.linkedin.com/in/akash-hubballi/

