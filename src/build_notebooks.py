"""Generate the 4 structured Jupyter Notebooks for the analytics workflow."""

from __future__ import annotations

from pathlib import Path
import nbformat as nbf

from src.config import NOTEBOOKS_DIR


def md(text: str):
    return nbf.v4.new_markdown_cell(text.strip())


def code(src: str):
    return nbf.v4.new_code_cell(src.strip())


def save_nb(cells: list, filename: str) -> None:
    nb = nbf.v4.new_notebook()
    nb["cells"] = cells
    nb["metadata"]["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    NOTEBOOKS_DIR.mkdir(parents=True, exist_ok=True)
    with open(NOTEBOOKS_DIR / filename, "w", encoding="utf-8") as f:
        nbf.write(nb, f)


def build_all_notebooks() -> None:
    # Notebook 1: Data Cleaning & Validation
    save_nb(
        [
            md(
                "# Stage 1 & 2: Data Collection, Cleaning & Validation\n"
                "**Objective:** Load the 7 raw Olist E-Commerce tables, audit missing values & duplicates, "
                "validate chronological order timestamps, prevent review fan-out joins, and export `fact_orders_analytical.csv`."
            ),
            code(
                "import sys\nfrom pathlib import Path\n"
                "sys.path.insert(0, str(Path('..').resolve()))\n"
                "import json, pandas as pd\n"
                "from src.data_cleaning import load_raw_tables, run_cleaning\n"
                "from src.config import DATA_PROCESSED_DIR"
            ),
            md("## 1. Raw Dataset Audit"),
            code(
                "raw = load_raw_tables()\n"
                "for name, df in raw.items():\n"
                "    print(f'{name:22s} | rows={len(df):7,d} | cols={df.shape[1]:2d} | total_nulls={int(df.isna().sum().sum()):,d}')"
            ),
            md(
                "## 2. Run Automated Cleaning & Validation Pipeline\n"
                "- **Orders:** Deduplicates `order_id`, parses 5 timestamps, nullifies 165 erroneous carrier dates earlier than purchase, excludes 8 delivered orders missing delivery timestamps.\n"
                "- **Reviews:** Collapses 551 duplicate per-order reviews (1 row per `order_id`) so joins never inflate revenue.\n"
                "- **Customers:** Preserves `customer_unique_id` (96,096 real people vs 99,441 per-order `customer_id`s)."
            ),
            code(
                "audit = run_cleaning()\n"
                "print(json.dumps(audit, indent=2, default=str))"
            ),
            md("## 3. Post-Cleaning Schema & Null Check on `fact_orders_analytical.csv`"),
            code(
                "fact = pd.read_csv(DATA_PROCESSED_DIR / 'fact_orders_analytical.csv')\n"
                "print('Shape:', fact.shape)\n"
                "display(fact.head(3))\n"
                "print('\\nNulls per column:')\n"
                "print(fact.isna().sum()[fact.isna().sum() > 0])"
            ),
        ],
        "01_data_cleaning_and_validation.ipynb",
    )

    # Notebook 2: Exploratory Data Analysis
    save_nb(
        [
            md(
                "# Stage 3: Exploratory Data Analysis (EDA)\n"
                "**Objective:** Analyze monthly revenue & order trends, repeat-purchase frequency, "
                "top product categories, payment method mix, and state-level logistics performance."
            ),
            code(
                "import sys\nfrom pathlib import Path\n"
                "sys.path.insert(0, str(Path('..').resolve()))\n"
                "import json, pandas as pd\n"
                "from IPython.display import Image, display\n"
                "from src.eda_analysis import run_eda\n"
                "from src.config import DATA_PROCESSED_DIR, FIGURES_DIR"
            ),
            code(
                "eda_summary = run_eda()\n"
                "print(json.dumps(eda_summary, indent=2))"
            ),
            md("## Monthly Revenue & Order Volume Trend"),
            code(
                "monthly = pd.read_csv(DATA_PROCESSED_DIR / 'eda_monthly_trends.csv')\n"
                "display(monthly.tail(12))\n"
                "display(Image(filename=str(FIGURES_DIR / '01_monthly_revenue_orders_trend.png')))"
            ),
            md("## Top Product Categories & Customer Purchase Frequency"),
            code(
                "cats = pd.read_csv(DATA_PROCESSED_DIR / 'eda_category_performance.csv')\n"
                "display(cats.head(10))\n"
                "display(Image(filename=str(FIGURES_DIR / '02_top_categories_and_repeat_frequency.png')))"
            ),
            md("## Geographic Revenue & Payment Method Mix"),
            code(
                "states = pd.read_csv(DATA_PROCESSED_DIR / 'eda_state_performance.csv')\n"
                "display(states.head(10))\n"
                "display(Image(filename=str(FIGURES_DIR / '03_state_revenue_and_payment_mix.png')))"
            ),
        ],
        "02_exploratory_data_analysis.ipynb",
    )

    # Notebook 3: Cohort Retention, RFM Segmentation & Churn Analysis
    save_nb(
        [
            md(
                "# Stage 5, 6 & 7: Cohort Retention, RFM Segmentation & Churn Analysis\n"
                "**Objective:** Quantify monthly customer retention decay, segment 93,350 customers via RFM, "
                "and profile churn risk using a 180-day inactivity threshold validated on mature cohorts."
            ),
            code(
                "import sys\nfrom pathlib import Path\n"
                "sys.path.insert(0, str(Path('..').resolve()))\n"
                "import json, pandas as pd\n"
                "from IPython.display import Image, display\n"
                "from src.cohort_analysis import run_cohort_analysis\n"
                "from src.rfm_segmentation import run_rfm_segmentation\n"
                "from src.churn_analysis import run_churn_analysis\n"
                "from src.config import DATA_PROCESSED_DIR, FIGURES_DIR"
            ),
            md("## 1. Monthly Cohort Retention & Inter-Purchase Cadence"),
            code(
                "cohort_sum = run_cohort_analysis()\n"
                "print(json.dumps(cohort_sum, indent=2))\n"
                "display(Image(filename=str(FIGURES_DIR / '04_cohort_retention_heatmap.png')))"
            ),
            md("## 2. RFM Segmentation (NTILE(5) R/M + Domain-Calibrated F)"),
            code(
                "rfm_sum = run_rfm_segmentation()\n"
                "seg_df = pd.read_csv(DATA_PROCESSED_DIR / 'rfm_segment_summary.csv')\n"
                "display(seg_df)\n"
                "display(Image(filename=str(FIGURES_DIR / '05_rfm_segment_distribution.png')))"
            ),
            md("## 3. Customer Churn Lifecycle & Mature-Cohort Drivers"),
            code(
                "churn_sum = run_churn_analysis()\n"
                "display(pd.read_csv(DATA_PROCESSED_DIR / 'churn_status_summary.csv'))\n"
                "display(pd.read_csv(DATA_PROCESSED_DIR / 'churn_by_first_review.csv'))\n"
                "display(Image(filename=str(FIGURES_DIR / '06_churn_recency_and_lifecycle_split.png')))"
            ),
        ],
        "03_cohort_rfm_churn_analysis.ipynb",
    )

    # Notebook 4: Delivery SLA, Review Score & Repeat Purchase Impact
    save_nb(
        [
            md(
                "# Stage 8: Delivery SLA & Review Score Impact on Retention\n"
                "**Objective:** Quantify how shipping delays relative to estimated delivery dates impact "
                "customer review scores and suppress repeat-purchase conversion in mature cohorts."
            ),
            code(
                "import sys\nfrom pathlib import Path\n"
                "sys.path.insert(0, str(Path('..').resolve()))\n"
                "import json, pandas as pd\n"
                "from IPython.display import Image, display\n"
                "from src.delivery_review_analysis import run_delivery_review_analysis\n"
                "from src.verify_python_sql_consistency import verify_all\n"
                "from src.config import DATA_PROCESSED_DIR, FIGURES_DIR"
            ),
            md("## 1. Delivery Delay Buckets vs. Review Score & Mature Repeat Rate"),
            code(
                "deliv_sum = run_delivery_review_analysis()\n"
                "print('Pearson r (delay vs review):', deliv_sum['pearson_delay_vs_review'])\n"
                "print('Spearman r (delay vs review):', deliv_sum['spearman_delay_vs_review'])\n"
                "display(pd.read_csv(DATA_PROCESSED_DIR / 'delivery_delay_review_summary.csv'))\n"
                "display(pd.read_csv(DATA_PROCESSED_DIR / 'first_order_delay_retention.csv'))\n"
                "display(Image(filename=str(FIGURES_DIR / '07_delivery_delay_review_and_repeat_impact.png')))"
            ),
            md("## 2. Automated Python vs. SQL Parity Verification"),
            code("verify_all()"),
        ],
        "04_delivery_review_impact_analysis.ipynb",
    )


if __name__ == "__main__":
    build_all_notebooks()
    print("Built all 4 notebooks in notebooks/.")
