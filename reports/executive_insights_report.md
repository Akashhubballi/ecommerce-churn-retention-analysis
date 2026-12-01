# Executive Insights & Business Recommendations Report

**Dataset:** Olist Brazilian E-Commerce (2016-09-04 to 2018-08-29 delivered orders)  
**Scope:** 96,470 validated delivered orders | 93,350 unique customers | R$ 15,421,226.31 total revenue

---

## 1. Executive Summary

Olist's primary growth bottleneck is **post-first-purchase retention**, not top-of-funnel acquisition:
- **97.00% of customers (90,549)** purchased only once; only **2,801 customers (3.00%)** placed 2 or more delivered orders.
- Cohort retention decays sharply after Month 0: weighted Month +1 retention averages **0.48%**, stabilizing around **0.23%–0.34%** in Months +2 to +6.
- Among repeat customers (excluding same-day split orders), the median time to second purchase is **76.8 days** (75th percentile = **179.6 days**), providing an empirical foundation for a **90-day At-Risk** trigger and a **180-day Churn** cutoff.

---

## 2. Key Analytical Findings

### A. RFM Segmentation & Revenue Concentration
- **Potential Loyalists (21,827 customers | 23.38%)** represent **R$ 5.16M (33.44% of total revenue)**. These are recent (`avg recency 90.5 days`) high/mid-ticket first-time buyers (`avg spend R$ 236.26`) currently inside the optimal 90-day reorder window.
- **At Risk (High-Value) (14,776 customers | 15.83%)** account for **R$ 4.53M (29.41% of total revenue)** with the second-highest average spend (**R$ 306.90**) but an average inactivity of **392.5 days**.
- **Champions (983 customers | 1.05%)** average **2.18 orders**, **R$ 372.91 LTV**, and **4.28 ★** satisfaction.

### B. Churn Lifecycle & Early Warning Signals
- Under the 180-day inactivity definition as of `2018-08-29`:
  - **Active (<=90d):** 18,514 customers (19.83%) | R$ 3.12M | 3.81% experienced late delivery.
  - **At-Risk (91–180d):** 19,706 customers (21.11%) | R$ 3.34M | **10.17% experienced late delivery** (highest late-delivery concentration, reflecting Q1 2018 carrier disruptions).
  - **Churned (>180d):** 55,130 customers (59.06%) | R$ 8.95M.

### C. Delivery Delays Directly Erode Satisfaction & Repeat Conversion
- Across 95,824 reviewed delivered orders, delivery delay negatively correlates with review score (**Pearson r = -0.2674**, **Spearman r = -0.1764**).
- **Review Cliff:**
  - Early deliveries (>3d early): **4.30 ★** avg score (**6.51%** 1-star rate).
  - Slightly late (1–5d): drops to **2.99 ★** (**33.61%** 1-star rate).
  - Moderately late (6–14d): collapses to **1.74 ★** (**68.63%** 1-star rate).
  - Severely late (15d+): **1.72 ★** (**68.99%** 1-star rate).
- **Retention Penalty (Mature Cohorts >=180d, n = 56,034):**
  - Customers whose first order arrived **On-Time/Early** repeated at **4.04%** (vs. **3.11%** for late first deliveries — a **23.0% relative drop** in repeat purchase conversion).
  - Severely late first orders (15d+) saw repeat conversion fall to **2.65%**, even though those customers had higher average initial spend (R$ 189.50 vs. R$ 162.76 for early deliveries).

---

## 3. Actionable Business Recommendations

| Priority | Target Segment / Issue | Recommended Action | Expected Business Impact |
| :--- | :--- | :--- | :--- |
| **P0** | **Potential Loyalists** (21,827 recent buyers, R$ 5.16M) | Trigger automated Day-30 & Day-60 second-order incentives (free shipping or R$ 20 voucher before the 76.8-day median reorder mark). | Lifting repeat rate from 3.0% to 5.0% adds ~436 repeat orders (~R$ 103k+ incremental revenue per cycle). |
| **P1** | **High-Value Late Deliveries** (6.77% late orders; 10.17% in At-Risk) | Auto-issue proactive apology + instant store credit when carrier tracking crosses estimated delivery date +1 day, before a 1-star review is submitted. | Mitigates the 4.30★ -> 1.74★ satisfaction cliff and protects the 4.04% baseline repeat rate. |
| **P2** | **At Risk (High-Value)** (14,776 customers, R$ 4.53M) | Launch segmented win-back email/WhatsApp campaigns featuring category-matched cross-sells (`health_beauty`, `watches_gifts`, `bed_bath_table`). | Reactivating just 3% of this high-AOV pool (~443 customers at R$ 306.90) recovers ~R$ 136k in high-margin GMV. |
| **P3** | **Champions & Loyalists** (1,809 repeat VIPs) | Introduce a VIP tier with priority fulfillment and early access to seasonal promotions (`2017-11` Black Friday spike playbook). | Protects top 3.7% revenue-generating repeat core and increases order frequency beyond 2.18. |
