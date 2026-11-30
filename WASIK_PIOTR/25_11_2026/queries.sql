-- Automotive Service Management System - SQL Queries

-- 1. List all unfinished service orders (status received or in_progress), including the customer, vehicle and assigned mechanic details.
SELECT
    so.id AS order_id,
    so.status,
    so.received_at,
    so.completed_at,
    so.description,
    c.id AS customer_id,
    c.first_name AS customer_first_name,
    c.last_name AS customer_last_name,
    c.phone AS customer_phone,
    c.email AS customer_email,
    v.id AS vehicle_id,
    v.brand AS vehicle_brand,
    v.model AS vehicle_model,
    v.year AS vehicle_year,
    v.registration_no,
    v.vin,
    m.id AS mechanic_id,
    m.first_name AS mechanic_first_name,
    m.last_name AS mechanic_last_name,
    m.specialization AS mechanic_specialization
FROM service_orders so
JOIN vehicles v ON v.id = so.vehicle_id
JOIN customers c ON c.id = v.customer_id
JOIN mechanics m ON m.id = so.mechanic_id
WHERE so.status IN ('received', 'in_progress')
ORDER BY so.received_at DESC, so.id DESC;

-- 2. Show the number of service orders handled by every mechanic, including mechanics with zero orders.
SELECT
    m.id AS mechanic_id,
    m.first_name,
    m.last_name,
    m.specialization,
    m.active,
    COUNT(so.id) AS orders_count
FROM mechanics m
LEFT JOIN service_orders so ON so.mechanic_id = m.id
GROUP BY m.id, m.first_name, m.last_name, m.specialization, m.active
ORDER BY orders_count DESC, m.id ASC;

-- 3. Find all vehicles that have never had a service order.
SELECT
    v.id AS vehicle_id,
    v.customer_id,
    v.brand,
    v.model,
    v.year,
    v.registration_no,
    v.vin
FROM vehicles v
LEFT JOIN service_orders so ON so.vehicle_id = v.id
WHERE so.id IS NULL
ORDER BY v.id ASC;

-- 4. Calculate the total value of every service order by summing its service-line final_price values. Include orders with no service lines and show their total as 0.
SELECT
    so.id AS order_id,
    so.status,
    so.received_at,
    COALESCE(SUM(os.final_price), 0) AS total_value
FROM service_orders so
LEFT JOIN order_services os ON os.order_id = so.id
GROUP BY so.id, so.status, so.received_at
ORDER BY so.id ASC;

-- 5. Find the THREE most frequently performed services. Rank them by the number of orders in which they appear.
SELECT
    s.id AS service_id,
    s.name AS service_name,
    s.base_price,
    COUNT(os.order_id) AS orders_count
FROM services s
JOIN order_services os ON os.service_id = s.id
GROUP BY s.id, s.name, s.base_price
ORDER BY orders_count DESC, s.id ASC
LIMIT 3;

-- 6. Calculate the workshop revenue for each month. Count only completed orders and group revenue by the completion month (completed_at).
SELECT
    strftime('%Y-%m', so.completed_at) AS completion_month,
    COALESCE(SUM(os.final_price), 0) AS monthly_revenue
FROM service_orders so
JOIN order_services os ON os.order_id = so.id
WHERE so.status = 'completed'
  AND so.completed_at IS NOT NULL
GROUP BY strftime('%Y-%m', so.completed_at)
ORDER BY completion_month ASC;

-- 7. Find customers who had more than TWO non-cancelled service orders in the last 12 months, measured from received_at.
SELECT
    c.id AS customer_id,
    c.first_name,
    c.last_name,
    c.phone,
    c.email,
    COUNT(so.id) AS orders_in_last_12_months
FROM customers c
JOIN vehicles v ON v.customer_id = c.id
JOIN service_orders so ON so.vehicle_id = v.id
WHERE so.status != 'cancelled'
  AND datetime(so.received_at) >= datetime(COALESCE(?, 'now'), '-12 months')
GROUP BY c.id, c.first_name, c.last_name, c.phone, c.email
HAVING COUNT(so.id) > 2
ORDER BY orders_in_last_12_months DESC, c.id ASC;
