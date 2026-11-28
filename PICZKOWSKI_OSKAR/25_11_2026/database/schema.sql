-- Automotive Service Management System
-- Database Schema

PRAGMA foreign_keys = ON;

CREATE TABLE customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT
);

CREATE TABLE vehicles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    brand TEXT NOT NULL,
    model TEXT NOT NULL,
    year INTEGER NOT NULL CHECK (year BETWEEN 1886 AND 2100),
    registration_no TEXT NOT NULL UNIQUE,
    vin TEXT NOT NULL UNIQUE,
    FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE RESTRICT ON UPDATE CASCADE
);

CREATE TABLE mechanics (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    specialization TEXT NOT NULL,
    active INTEGER NOT NULL CHECK (active IN (0, 1))
);

CREATE TABLE service_orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vehicle_id INTEGER NOT NULL,
    mechanic_id INTEGER NOT NULL,
    received_at TEXT NOT NULL,
    completed_at TEXT,
    status TEXT NOT NULL CHECK (status IN ('received', 'in_progress', 'completed', 'cancelled')),
    description TEXT NOT NULL,
    FOREIGN KEY (vehicle_id) REFERENCES vehicles(id) ON DELETE RESTRICT ON UPDATE CASCADE,
    FOREIGN KEY (mechanic_id) REFERENCES mechanics(id) ON DELETE RESTRICT ON UPDATE CASCADE
);

CREATE TABLE services (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    base_price REAL NOT NULL CHECK (base_price >= 0)
);

CREATE TABLE order_services (
    order_id INTEGER NOT NULL,
    service_id INTEGER NOT NULL,
    hours_worked REAL NOT NULL CHECK (hours_worked > 0),
    final_price REAL NOT NULL CHECK (final_price >= 0),
    PRIMARY KEY (order_id, service_id),
    FOREIGN KEY (order_id) REFERENCES service_orders(id) ON DELETE CASCADE ON UPDATE CASCADE,
    FOREIGN KEY (service_id) REFERENCES services(id) ON DELETE RESTRICT ON UPDATE CASCADE
);

-- Indexes
-- 1. Speeds up filtering service orders by status (e.g., finding 'received' or 'in_progress' orders)
--    and calculating monthly revenue on 'completed' orders.
CREATE INDEX idx_service_orders_status ON service_orders(status);

-- 2. Speeds up joins and lookups of service orders by vehicle_id (e.g., customer order history
--    and checking which vehicles have never been serviced).
CREATE INDEX idx_service_orders_vehicle_id ON service_orders(vehicle_id);

-- 3. Speeds up lookups of vehicles owned by a specific customer and joins between customers and vehicles.
CREATE INDEX idx_vehicles_customer_id ON vehicles(customer_id);
