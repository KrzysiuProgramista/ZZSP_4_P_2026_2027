-- 1. Which unfinished orders contain customer, car and mechanic data?
SELECT so.id AS order_id, so.status, so.received_at, so.description,
 cu.id AS customer_id, cu.first_name AS customer_first_name, cu.last_name AS customer_last_name,
 cu.phone, cu.email, car.id AS vehicle_id, car.brand, car.model, car.year,
 car.registration_no, car.vin, tech.id AS mechanic_id,
 tech.first_name AS mechanic_first_name, tech.last_name AS mechanic_last_name, tech.specialization
FROM customers cu JOIN vehicles car ON car.customer_id=cu.id
JOIN service_orders so ON so.vehicle_id=car.id
JOIN mechanics tech ON tech.id=so.mechanic_id
WHERE so.status='received' OR so.status='in_progress'
ORDER BY so.id;

-- 2. How many orders has each mechanic handled (also zero)?
SELECT m.id, m.first_name, m.last_name,
 (SELECT COUNT(*) FROM service_orders o WHERE o.mechanic_id=m.id) AS order_count
FROM mechanics m ORDER BY m.id;

-- 3. Which vehicles have no orders?
SELECT v.id, v.customer_id, v.brand, v.model, v.year, v.registration_no, v.vin
FROM vehicles v LEFT JOIN service_orders o ON o.vehicle_id=v.id
WHERE o.id IS NULL ORDER BY v.id;

-- 4. What is each order's total, including orders without service lines?
SELECT o.id AS order_id, o.status,
 COALESCE((SELECT SUM(line.final_price) FROM order_services line WHERE line.order_id=o.id), 0) AS total_value
FROM service_orders o ORDER BY o.id;

-- 5. Which three services have appeared in the most orders?
SELECT s.id, s.name, COUNT(line.order_id) AS orders_count
FROM order_services line JOIN services s ON s.id=line.service_id
GROUP BY s.id, s.name ORDER BY orders_count DESC, s.id ASC LIMIT 3;

-- 6. What is revenue by completion month for completed orders?
WITH completed_lines AS (
 SELECT substr(o.completed_at,1,7) AS completion_month, line.final_price
 FROM service_orders o LEFT JOIN order_services line ON line.order_id=o.id
 WHERE o.status='completed' AND o.completed_at IS NOT NULL
)
SELECT completion_month, COALESCE(SUM(final_price),0) AS revenue
FROM completed_lines GROUP BY completion_month ORDER BY completion_month;

-- 7. Which customers placed more than two non-cancelled orders in the past year?
WITH recent_counts AS (
 SELECT v.customer_id, COUNT(o.id) AS order_count
 FROM service_orders o JOIN vehicles v ON v.id=o.vehicle_id
 WHERE o.status!='cancelled'
   AND o.received_at>=datetime('now','-12 months') AND o.received_at<=datetime('now')
 GROUP BY v.customer_id
)
SELECT c.id, c.first_name, c.last_name, recent_counts.order_count
FROM recent_counts JOIN customers c ON c.id=recent_counts.customer_id
WHERE recent_counts.order_count>2
ORDER BY recent_counts.order_count DESC,c.id;
