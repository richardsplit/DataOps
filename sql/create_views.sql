-- Customer Lifetime Value View
CREATE OR REPLACE VIEW analytics.vw_customer_ltv AS
SELECT 
    dc.customer_id,
    dc.full_name,
    dc.email,
    dc.customer_tier,
    dc.customer_status,
    dc.customer_since_date,
    COUNT(DISTINCT fo.order_id) as total_orders,
    SUM(fo.total_amount) as lifetime_value,
    AVG(fo.total_amount) as avg_order_value,
    MIN(fo.order_date) as first_order_date,
    MAX(fo.order_date) as last_order_date,
    DATEDIFF('day', MAX(fo.order_date), CURRENT_DATE) as days_since_last_order
FROM analytics.dim_customers dc
LEFT JOIN analytics.fact_orders fo ON dc.customer_key = fo.customer_key
GROUP BY 
    dc.customer_id,
    dc.full_name,
    dc.email,
    dc.customer_tier,
    dc.customer_status,
    dc.customer_since_date
ORDER BY lifetime_value DESC;

-- Monthly Revenue Trend
CREATE OR REPLACE VIEW analytics.vw_monthly_revenue AS
SELECT 
    DATE_TRUNC('month', order_date) as month,
    COUNT(DISTINCT order_id) as order_count,
    COUNT(DISTINCT customer_key) as unique_customers,
    SUM(total_amount) as total_revenue,
    AVG(total_amount) as avg_order_value,
    SUM(quantity) as total_items_sold
FROM analytics.fact_orders
WHERE status = 'completed'
GROUP BY DATE_TRUNC('month', order_date)
ORDER BY month DESC;

-- Top Customers by Revenue
CREATE OR REPLACE VIEW analytics.vw_top_customers AS
SELECT 
    dc.customer_id,
    dc.full_name,
    dc.email,
    dc.customer_tier,
    COUNT(fo.order_id) as order_count,
    SUM(fo.total_amount) as total_revenue,
    AVG(fo.total_amount) as avg_order_value,
    MAX(fo.order_date) as last_order_date
FROM analytics.dim_customers dc
INNER JOIN analytics.fact_orders fo ON dc.customer_key = fo.customer_key
WHERE fo.status = 'completed'
GROUP BY 
    dc.customer_id,
    dc.full_name,
    dc.email,
    dc.customer_tier
ORDER BY total_revenue DESC
LIMIT 100;

-- Order Status Summary
CREATE OR REPLACE VIEW analytics.vw_order_status_summary AS
SELECT 
    status,
    COUNT(*) as order_count,
    SUM(total_amount) as total_amount,
    AVG(total_amount) as avg_amount,
    MIN(order_date) as earliest_order,
    MAX(order_date) as latest_order
FROM analytics.fact_orders
GROUP BY status
ORDER BY order_count DESC;

-- Daily Sales Performance
CREATE OR REPLACE VIEW analytics.vw_daily_performance AS
SELECT 
    DATE(order_date) as date,
    order_day_of_week,
    COUNT(*) as order_count,
    SUM(total_amount) as revenue,
    AVG(total_amount) as avg_order_value,
    SUM(CASE WHEN order_value_category = 'High Value' THEN 1 ELSE 0 END) as high_value_orders,
    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_orders,
    SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) as cancelled_orders
FROM analytics.fact_orders
GROUP BY DATE(order_date), order_day_of_week
ORDER BY date DESC;

-- Customer Cohort Analysis
CREATE OR REPLACE VIEW analytics.vw_customer_cohorts AS
SELECT 
    DATE_TRUNC('month', customer_since_date) as cohort_month,
    COUNT(DISTINCT customer_id) as cohort_size,
    AVG(lifetime_value) as avg_ltv,
    AVG(total_orders) as avg_orders_per_customer,
    SUM(CASE WHEN customer_status = 'Active' THEN 1 ELSE 0 END) as active_customers,
    SUM(CASE WHEN customer_status = 'At Risk' THEN 1 ELSE 0 END) as at_risk_customers,
    SUM(CASE WHEN customer_status = 'Lost' THEN 1 ELSE 0 END) as lost_customers
FROM analytics.dim_customers
GROUP BY DATE_TRUNC('month', customer_since_date)
ORDER BY cohort_month DESC;
