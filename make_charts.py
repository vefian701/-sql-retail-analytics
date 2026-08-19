import sqlite3
import matplotlib.pyplot as plt

conn = sqlite3.connect("retail_analytics.db")

# Chart 1: Monthly revenue trend
q1 = """
SELECT strftime('%Y-%m', o.order_date) AS month,
       SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)) AS revenue
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.order_status = 'Delivered'
GROUP BY 1 ORDER BY 1;
"""
cur = conn.cursor()
cur.execute(q1)
rows = cur.fetchall()
months = [r[0] for r in rows]
revenue = [r[1] / 100000 for r in rows]  # in lakhs

fig, ax = plt.subplots(figsize=(11, 4.5))
colors = ['#d64545' if m[5:7] in ('10', '11') else '#2c6e91' for m in months]
ax.bar(months, revenue, color=colors)
ax.set_title("Monthly Revenue Trend (₹ Lakhs) — Festive Season (Oct-Nov) Highlighted", fontsize=12)
ax.set_ylabel("Revenue (₹ Lakhs)")
ax.set_xticklabels(months, rotation=60, ha='right', fontsize=8)
plt.tight_layout()
plt.savefig("monthly_revenue_trend.png", dpi=140)
plt.close()

# Chart 2: Top 10 products by revenue
q2 = """
SELECT p.product_name, SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)) AS revenue
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
JOIN orders o ON o.order_id = oi.order_id
WHERE o.order_status = 'Delivered'
GROUP BY p.product_id, p.product_name
ORDER BY revenue DESC
LIMIT 10;
"""
cur.execute(q2)
rows = cur.fetchall()
names = [r[0] for r in rows][::-1]
revs = [r[1] / 100000 for r in rows][::-1]

fig, ax = plt.subplots(figsize=(9, 5))
ax.barh(names, revs, color='#2c6e91')
ax.set_title("Top 10 Products by Revenue (₹ Lakhs)", fontsize=12)
ax.set_xlabel("Revenue (₹ Lakhs)")
plt.tight_layout()
plt.savefig("top_products.png", dpi=140)
plt.close()

# Chart 3: RFM segment distribution
q3 = """
WITH customer_orders AS (
    SELECT c.customer_id, MAX(o.order_date) AS last_order_date,
           COUNT(DISTINCT o.order_id) AS frequency,
           SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)) AS monetary
    FROM customers c
    JOIN orders o ON o.customer_id = c.customer_id
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.order_status = 'Delivered'
    GROUP BY c.customer_id
)
SELECT
    CASE
        WHEN frequency >= 5 AND monetary >= 8000 THEN 'Champion'
        WHEN frequency >= 3 THEN 'Loyal'
        WHEN CAST(julianday('2025-12-31') - julianday(last_order_date) AS INT) > 180 THEN 'At Risk'
        ELSE 'New / Occasional'
    END AS segment,
    COUNT(*) AS customers
FROM customer_orders
GROUP BY segment;
"""
cur.execute(q3)
rows = cur.fetchall()
labels = [r[0] for r in rows]
sizes = [r[1] for r in rows]

fig, ax = plt.subplots(figsize=(6, 6))
colors_pie = ['#2c6e91', '#4ea8de', '#d64545', '#f2a541']
ax.pie(sizes, labels=[f"{l}\n({s})" for l, s in zip(labels, sizes)], autopct='%1.0f%%',
       colors=colors_pie, startangle=90)
ax.set_title("Customer RFM Segmentation", fontsize=12)
plt.tight_layout()
plt.savefig("rfm_segments.png", dpi=140)
plt.close()

conn.close()
print("Charts saved.")
