# Retail Sales Analytics — SQL Business Insights Project

**A SQL-driven analysis of a simulated Indian D2C e-commerce business (2024–2025), built to answer the questions a Sales/Growth/Consulting stakeholder would actually ask — not just to demonstrate syntax.**

## Business Context

The company sells across 6 categories (Electronics, Apparel, Home & Kitchen, Beauty & Personal Care, Grocery, Sports & Fitness) to 800 customers across 4 regions of India. Leadership wants to know: **where is revenue coming from, who are our best customers, and where's the growth opportunity?**

## Dataset & Schema

4 tables, ~6,700 order line items across 2,282 delivered orders.

```
customers (customer_id, customer_name, city, region, segment, signup_date)
products  (product_id, product_name, category, sub_category, unit_price)
orders    (order_id, customer_id, order_date, order_status)
order_items (order_item_id, order_id, product_id, quantity, unit_price, discount_pct)
```

`orders` → `customers` (many-to-one) · `order_items` → `orders` and `products` (many-to-one each)

## Tools Used

SQL (SQLite, portable to PostgreSQL/MySQL) · Python (data generation + charting) · matplotlib

## Key Findings

1. **Total revenue: ₹2.46 Cr across 2,282 orders** (avg order value ≈ ₹10,784).
2. **Festive season (Oct–Nov) drove 38.4% of all revenue** despite being ~17% of the calendar — inventory and ad-spend planning should weight heavily toward Q3-end.
3. **72.4% repeat purchase rate** — most customers who buy once, buy again. Retention marketing has a strong base to build on.
4. **Nightwear Set, Badminton Racquet Set, and Mobile Cover** are the top 3 revenue-driving SKUs — none of them the highest-priced items, suggesting volume matters more than ticket size here.
5. **South region leads on Home & Kitchen and Electronics**; North leads on Apparel — a case for region-specific merchandising.
6. Customers with **no discount actually spend more per line (₹4,588) than customers on 15–20% discounts (₹3,902)** — discounting isn't clearly buying bigger baskets in this dataset, a flag worth investigating before scaling promotions.
7. **20 customers are flagged "at risk"** (>90 days since last order) — a ready-made win-back campaign list, generated straight from SQL.

![Monthly Revenue Trend](monthly_revenue_trend.png)
![Top 10 Products](top_products.png)
![RFM Segmentation](rfm_segments.png)

## SQL Techniques Demonstrated

| Technique | Where used |
|---|---|
| Multi-table `JOIN`s | Nearly every query |
| `GROUP BY` + aggregate functions | Revenue overview, category mix |
| `CTE`s (`WITH`) | RFM segmentation, cohort analysis, running totals |
| Window functions (`LAG`, `RANK`, `SUM OVER`) | MoM growth, running totals, top customer per region |
| Correlated & scalar subqueries | Repeat purchase rate, churn list, festive % of total |
| `CASE` statements | RFM segments, discount bands, new vs. returning |
| Date functions (`strftime`, `julianday`) | Time-series and recency analysis |

## Files

- `retail_analytics.db` — SQLite database
- `generate_data.py` — synthetic data generator (reproducible, seeded)
- `queries.sql` — all 12 analysis queries, commented with the business question each answers
- `run_queries.py` — runs every query and prints results
- `make_charts.py` — generates the charts above
- `*.png` — chart outputs

## How to Run

```bash
python3 generate_data.py     # builds retail_analytics.db
python3 run_queries.py       # runs all queries, prints results
python3 make_charts.py       # regenerates the charts
```

Or open `retail_analytics.db` in any SQLite client (DB Browser for SQLite, DBeaver) and run `queries.sql` directly.

## Next Steps

- Push to a live dashboard (Looker Studio / Power BI) for stakeholder self-serve.
- A/B test discount bands against basket size to validate finding #6.
- Extend RFM into a full customer lifetime value (CLV) model.
