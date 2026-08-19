/* =====================================================================
   RETAIL SALES ANALYTICS — SQL PORTFOLIO PROJECT
   Dataset: Simulated Indian D2C e-commerce business (2024-2025)
   Tables : customers, products, orders, order_items
   Engine : SQLite (portable to PostgreSQL/MySQL with minor date-fn tweaks)
   =====================================================================
   Each query below answers a specific business question a Sales/Ops/
   Consulting stakeholder would actually ask. Grouped by theme.
   ===================================================================== */


/* ---------------------------------------------------------------------
   1. REVENUE OVERVIEW
   Q: What's our total revenue, order volume, and average order value
      for delivered orders?
--------------------------------------------------------------------- */
SELECT
    COUNT(DISTINCT o.order_id)                                   AS total_orders,
    ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)), 2) AS total_revenue_inr,
    ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct))
          / COUNT(DISTINCT o.order_id), 2)                        AS avg_order_value_inr
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.order_status = 'Delivered';


/* ---------------------------------------------------------------------
   2. MONTH-OVER-MONTH REVENUE GROWTH  (Window function: LAG)
   Q: Is revenue growing month over month, and by how much (%)?
--------------------------------------------------------------------- */
WITH monthly_revenue AS (
    SELECT
        strftime('%Y-%m', o.order_date)                             AS month,
        ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)), 2) AS revenue
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.order_status = 'Delivered'
    GROUP BY 1
)
SELECT
    month,
    revenue,
    LAG(revenue) OVER (ORDER BY month)                            AS prev_month_revenue,
    ROUND(
        (revenue - LAG(revenue) OVER (ORDER BY month)) * 100.0
        / LAG(revenue) OVER (ORDER BY month), 1
    )                                                              AS mom_growth_pct
FROM monthly_revenue
ORDER BY month;


/* ---------------------------------------------------------------------
   3. TOP 10 PRODUCTS BY REVENUE  (Join + aggregation)
   Q: Which products should we double down on for inventory/marketing?
--------------------------------------------------------------------- */
SELECT
    p.product_name,
    p.category,
    SUM(oi.quantity)                                              AS units_sold,
    ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)), 2) AS revenue_inr
FROM order_items oi
JOIN products p ON p.product_id = oi.product_id
JOIN orders o ON o.order_id = oi.order_id
WHERE o.order_status = 'Delivered'
GROUP BY p.product_id, p.product_name, p.category
ORDER BY revenue_inr DESC
LIMIT 10;


/* ---------------------------------------------------------------------
   4. CATEGORY x REGION REVENUE MIX
   Q: Which category-region combinations drive the business, and where
      are the white-space opportunities?
--------------------------------------------------------------------- */
SELECT
    c.region,
    p.category,
    ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)), 2) AS revenue_inr
FROM order_items oi
JOIN products p  ON p.product_id = oi.product_id
JOIN orders o    ON o.order_id = oi.order_id
JOIN customers c ON c.customer_id = o.customer_id
WHERE o.order_status = 'Delivered'
GROUP BY c.region, p.category
ORDER BY c.region, revenue_inr DESC;


/* ---------------------------------------------------------------------
   5. CUSTOMER RFM SEGMENTATION  (CTE + CASE)
   Q: Who are our high-value customers vs. at-risk ones? (Recency,
      Frequency, Monetary — a standard consulting/CRM framework)
--------------------------------------------------------------------- */
WITH customer_orders AS (
    SELECT
        c.customer_id,
        c.customer_name,
        c.segment,
        MAX(o.order_date)                                           AS last_order_date,
        COUNT(DISTINCT o.order_id)                                   AS frequency,
        ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)), 2) AS monetary
    FROM customers c
    JOIN orders o ON o.customer_id = c.customer_id
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.order_status = 'Delivered'
    GROUP BY c.customer_id, c.customer_name, c.segment
)
SELECT
    customer_id,
    customer_name,
    segment,
    frequency,
    monetary,
    CAST(julianday('2025-12-31') - julianday(last_order_date) AS INT) AS days_since_last_order,
    CASE
        WHEN frequency >= 5 AND monetary >= 8000 THEN 'Champion'
        WHEN frequency >= 3 THEN 'Loyal'
        WHEN CAST(julianday('2025-12-31') - julianday(last_order_date) AS INT) > 180 THEN 'At Risk'
        ELSE 'New / Occasional'
    END                                                                AS rfm_segment
FROM customer_orders
ORDER BY monetary DESC;


/* ---------------------------------------------------------------------
   6. REPEAT PURCHASE RATE  (Subquery)
   Q: What % of customers who ordered are repeat buyers vs one-time?
--------------------------------------------------------------------- */
SELECT
    COUNT(*)                                                        AS total_customers_with_orders,
    SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END)                 AS repeat_customers,
    ROUND(100.0 * SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END) / COUNT(*), 1) AS repeat_rate_pct
FROM (
    SELECT customer_id, COUNT(DISTINCT order_id) AS order_count
    FROM orders
    WHERE order_status = 'Delivered'
    GROUP BY customer_id
) sub;


/* ---------------------------------------------------------------------
   7. RUNNING TOTAL REVENUE  (Window function: SUM OVER)
   Q: Show a cumulative revenue curve for the year (used in dashboards).
--------------------------------------------------------------------- */
WITH daily_revenue AS (
    SELECT
        o.order_date,
        SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)) AS revenue
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.order_status = 'Delivered'
    GROUP BY o.order_date
)
SELECT
    order_date,
    ROUND(revenue, 2)                                               AS daily_revenue,
    ROUND(SUM(revenue) OVER (ORDER BY order_date), 2)               AS running_total_revenue
FROM daily_revenue
ORDER BY order_date;


/* ---------------------------------------------------------------------
   8. TOP CUSTOMER PER REGION  (Window function: RANK)
   Q: Who is the highest-value customer in each region? (account
      management / key-account prioritization)
--------------------------------------------------------------------- */
WITH customer_region_value AS (
    SELECT
        c.region,
        c.customer_name,
        ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)), 2) AS revenue,
        RANK() OVER (
            PARTITION BY c.region
            ORDER BY SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)) DESC
        ) AS rank_in_region
    FROM customers c
    JOIN orders o ON o.customer_id = c.customer_id
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.order_status = 'Delivered'
    GROUP BY c.region, c.customer_id, c.customer_name
)
SELECT region, customer_name, revenue
FROM customer_region_value
WHERE rank_in_region = 1
ORDER BY revenue DESC;


/* ---------------------------------------------------------------------
   9. NEW VS RETURNING CUSTOMERS BY MONTH  (Subquery + CASE)
   Q: Is growth coming from new customer acquisition or repeat orders?
--------------------------------------------------------------------- */
WITH first_orders AS (
    SELECT customer_id, MIN(order_date) AS first_order_date
    FROM orders
    WHERE order_status = 'Delivered'
    GROUP BY customer_id
)
SELECT
    strftime('%Y-%m', o.order_date)                                 AS month,
    SUM(CASE WHEN o.order_date = f.first_order_date THEN 1 ELSE 0 END) AS new_customer_orders,
    SUM(CASE WHEN o.order_date != f.first_order_date THEN 1 ELSE 0 END) AS returning_customer_orders
FROM orders o
JOIN first_orders f ON f.customer_id = o.customer_id
WHERE o.order_status = 'Delivered'
GROUP BY 1
ORDER BY 1;


/* ---------------------------------------------------------------------
   10. DISCOUNT IMPACT ON ORDER SIZE
   Q: Are discounts actually driving bigger basket sizes, or just
      eating margin?
--------------------------------------------------------------------- */
SELECT
    CASE
        WHEN oi.discount_pct = 0 THEN 'No Discount'
        WHEN oi.discount_pct <= 0.10 THEN 'Low (5-10%)'
        ELSE 'High (15-20%)'
    END                                                              AS discount_band,
    COUNT(*)                                                         AS line_items,
    ROUND(AVG(oi.quantity), 2)                                       AS avg_qty_per_line,
    ROUND(AVG(oi.quantity * oi.unit_price * (1 - oi.discount_pct)), 2) AS avg_line_revenue_inr
FROM order_items oi
JOIN orders o ON o.order_id = oi.order_id
WHERE o.order_status = 'Delivered'
GROUP BY discount_band
ORDER BY avg_line_revenue_inr DESC;


/* ---------------------------------------------------------------------
   11. CHURN RISK LIST  (Subquery)
   Q: Which previously active customers haven't ordered in 90+ days?
      (For a win-back email campaign)
--------------------------------------------------------------------- */
SELECT
    c.customer_id,
    c.customer_name,
    c.region,
    c.segment,
    MAX(o.order_date)                                               AS last_order_date,
    CAST(julianday('2025-12-31') - julianday(MAX(o.order_date)) AS INT) AS days_since_last_order
FROM customers c
JOIN orders o ON o.customer_id = c.customer_id
WHERE o.order_status = 'Delivered'
GROUP BY c.customer_id, c.customer_name, c.region, c.segment
HAVING days_since_last_order > 90
ORDER BY days_since_last_order DESC
LIMIT 20;


/* ---------------------------------------------------------------------
   12. FESTIVE SEASON EFFECT  (Oct-Nov vs. rest of year)
   Q: How much does the Diwali/festive season contribute to annual
      revenue? (Relevant for inventory + marketing spend planning)
--------------------------------------------------------------------- */
SELECT
    CASE WHEN CAST(strftime('%m', o.order_date) AS INT) IN (10, 11)
         THEN 'Festive Season (Oct-Nov)' ELSE 'Rest of Year' END    AS period,
    ROUND(SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct)), 2) AS revenue_inr,
    ROUND(100.0 * SUM(oi.quantity * oi.unit_price * (1 - oi.discount_pct))
        / (SELECT SUM(oi2.quantity * oi2.unit_price * (1 - oi2.discount_pct))
           FROM order_items oi2
           JOIN orders o2 ON o2.order_id = oi2.order_id
           WHERE o2.order_status = 'Delivered'), 1)                 AS pct_of_annual_revenue
FROM orders o
JOIN order_items oi ON oi.order_id = o.order_id
WHERE o.order_status = 'Delivered'
GROUP BY period;
