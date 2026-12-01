PRAGMA foreign_keys=ON;

CREATE TABLE customers (
 id INTEGER PRIMARY KEY,
 first_name TEXT NOT NULL,
 last_name TEXT NOT NULL,
 phone TEXT NOT NULL,
 email TEXT
);
CREATE TABLE mechanics (
 id INTEGER PRIMARY KEY,
 first_name TEXT NOT NULL,
 last_name TEXT NOT NULL,
 specialization TEXT NOT NULL,
 active INTEGER NOT NULL CONSTRAINT mechanic_active_binary CHECK(active=0 OR active=1)
);
CREATE TABLE services (
 id INTEGER PRIMARY KEY,
 name TEXT NOT NULL CONSTRAINT unique_service_name UNIQUE,
 base_price REAL NOT NULL CONSTRAINT positive_base_price CHECK(base_price>=0)
);
CREATE TABLE vehicles (
 id INTEGER PRIMARY KEY,
 customer_id INTEGER NOT NULL,
 brand TEXT NOT NULL,
 model TEXT NOT NULL,
 year INTEGER NOT NULL CHECK(year>=1886 AND year<=2100),
 registration_no TEXT NOT NULL UNIQUE,
 vin TEXT NOT NULL UNIQUE,
 FOREIGN KEY(customer_id) REFERENCES customers(id)
);
CREATE TABLE service_orders (
 id INTEGER PRIMARY KEY,
 vehicle_id INTEGER NOT NULL,
 mechanic_id INTEGER NOT NULL,
 received_at TEXT NOT NULL,
 completed_at TEXT,
 status TEXT NOT NULL CHECK(status IN ('received','in_progress','completed','cancelled')),
 description TEXT NOT NULL,
 FOREIGN KEY(vehicle_id) REFERENCES vehicles(id),
 FOREIGN KEY(mechanic_id) REFERENCES mechanics(id)
);
CREATE TABLE order_services (
 order_id INTEGER NOT NULL,
 service_id INTEGER NOT NULL,
 hours_worked REAL NOT NULL CHECK(hours_worked>0),
 final_price REAL NOT NULL CHECK(final_price>=0),
 PRIMARY KEY(order_id,service_id),
 FOREIGN KEY(order_id) REFERENCES service_orders(id),
 FOREIGN KEY(service_id) REFERENCES services(id)
);
-- Supports looking up a customer's vehicles without scanning all cars.
CREATE INDEX customer_vehicle_lookup ON vehicles(customer_id);
-- Supports finding and counting assignments for a mechanic.
CREATE INDEX mechanic_order_lookup ON service_orders(mechanic_id);
-- Supports filtering orders by receipt date for the recent-customer query.
CREATE INDEX recent_order_lookup ON service_orders(received_at);
