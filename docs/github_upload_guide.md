# Git & GitHub Upload Instructions

Follow these steps to publish this project cleanly to GitHub for your Data Analyst portfolio and resume.

## 1. Initialize Git & Inspect Tracked Files

Notice that `.gitignore` excludes large raw/processed `.csv` files (`data/raw/*.csv`, `data/processed/*.csv`, `data/powerbi_exports/*.csv`) so your repository stays fast, lightweight, and within GitHub's 100 MB file limit, while anyone cloning the repo can reproduce all tables with two commands (`python -m src.download_data` and `python -m src.run_all`).

```powershell
cd C:\Users\hubba\.gemini\antigravity\scratch\ecommerce-churn-retention-analysis
git init
git status
```

Verify that `src/`, `sql/`, `notebooks/`, `powerbi/`, `reports/`, `docs/`, `README.md`, and `requirements.txt` are staged, and raw CSVs are ignored.

## 2. Create Initial Commit

```powershell
git add .
git commit -m "feat: complete end-to-end E-Commerce Customer Retention & Churn Analysis project"
```

## 3. Create a GitHub Repository & Push

1. Go to [github.com/new](https://github.com/new) and create a public repository named:
   `ecommerce-customer-retention-churn-analysis`
   (Leave **Add a README**, **.gitignore**, and **License** unchecked since they already exist locally.)
2. Connect your remote and push:

```powershell
git branch -M main
git remote add origin https://github.com/<your-username>/ecommerce-customer-retention-churn-analysis.git
git push -u origin main
```

## 4. Add Power BI Screenshots (Optional Portfolio Polish)

After opening `data/powerbi_exports/*.csv` in Power BI Desktop and building the 4 dashboard pages from `powerbi/dashboard_design_guide.md`:
1. Save your `.pbix` file as `powerbi/ecommerce_retention_dashboard.pbix` (or export high-res screenshots to `reports/figures/pbi_page1.png` .. `pbi_page4.png`).
2. Commit and push the visuals:
   ```powershell
   git add powerbi/ reports/figures/ README.md
   git commit -m "docs: add Power BI dashboard screenshots"
   git push
   ```

## 5. Resume Bullet Points (Ready to Copy)

- **Built an end-to-end E-Commerce Customer Retention & Churn Analytics pipeline** on 99,441 Olist orders (93,350 unique customers, R$ 15.42M revenue) using **Python (Pandas, NumPy, Matplotlib/Seaborn), MySQL 8.0, Jupyter, and Power BI**, achieving 100% automated parity between Python and SQL outputs.
- **Diagnosed a 97.0% single-order customer mix** via monthly cohort retention (`TIMESTAMPDIFF`) and inter-purchase survival analysis (76.8-day median reorder gap; P75 = 179.6 days), establishing data-backed 90-day At-Risk and 180-day Churn thresholds.
- **Engineered deterministic RFM segmentation** (`NTILE(5)` + domain-calibrated frequency tiers), isolating **21,827 Potential Loyalists** (R$ 5.16M, 33.4% of revenue) for 2nd-order conversion and **14,776 High-Value At-Risk customers** (R$ 4.53M) for win-back campaigns.
- **Quantified the retention cost of shipping delays** on mature cohorts (n = 56,034): late deliveries (6.77% of orders) depressed average review scores from **4.30★ to 1.72★** (15d+ late, 69.0% 1-star rate) and reduced repeat purchase conversion by **23.0% relative** (4.04% on-time vs. 3.11% late).
