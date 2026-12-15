-- Emergency Relief Stock & Distribution Coordinator (MySQL)
CREATE DATABASE IF NOT EXISTS relief_db;
USE relief_db;

CREATE TABLE IF NOT EXISTS relief_centres (
    centre_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    location VARCHAR(100) NOT NULL,
    contact VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS affected_locations (
    location_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    district VARCHAR(100) NOT NULL,
    population_affected INT NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS donors (
    donor_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    donor_type ENUM('Individual','NGO','Company','Government') NOT NULL,
    contact VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS items (
    item_id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL UNIQUE,
    category ENUM('Food','Water','Medical','Shelter','Hygiene','Clothing') NOT NULL,
    unit VARCHAR(20) NOT NULL
);

CREATE TABLE IF NOT EXISTS stock_entries (
    entry_id INT AUTO_INCREMENT PRIMARY KEY,
    donor_id INT NOT NULL,
    item_id INT NOT NULL,
    centre_id INT NOT NULL,
    quantity INT NOT NULL CHECK (quantity > 0),
    date_received DATE NOT NULL,
    FOREIGN KEY (donor_id) REFERENCES donors(donor_id),
    FOREIGN KEY (item_id) REFERENCES items(item_id),
    FOREIGN KEY (centre_id) REFERENCES relief_centres(centre_id)
);

CREATE TABLE IF NOT EXISTS requests (
    request_id INT AUTO_INCREMENT PRIMARY KEY,
    location_id INT NOT NULL,
    urgency ENUM('Critical','High','Medium','Low') NOT NULL,
    status ENUM('Pending','Approved','Reserved','Dispatched','Delivered','Rejected')
           NOT NULL DEFAULT 'Pending',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (location_id) REFERENCES affected_locations(location_id)
);

CREATE TABLE IF NOT EXISTS request_items (
    request_id INT NOT NULL,
    item_id INT NOT NULL,
    qty_requested INT NOT NULL CHECK (qty_requested > 0),
    PRIMARY KEY (request_id, item_id),
    FOREIGN KEY (request_id) REFERENCES requests(request_id),
    FOREIGN KEY (item_id) REFERENCES items(item_id)
);

CREATE TABLE IF NOT EXISTS reservations (
    reservation_id INT AUTO_INCREMENT PRIMARY KEY,
    request_id INT NOT NULL,
    item_id INT NOT NULL,
    centre_id INT NOT NULL,
    qty_reserved INT NOT NULL CHECK (qty_reserved > 0),
    FOREIGN KEY (request_id) REFERENCES requests(request_id),
    FOREIGN KEY (item_id) REFERENCES items(item_id),
    FOREIGN KEY (centre_id) REFERENCES relief_centres(centre_id)
);

CREATE TABLE IF NOT EXISTS dispatches (
    dispatch_id INT AUTO_INCREMENT PRIMARY KEY,
    request_id INT NOT NULL,
    centre_id INT NOT NULL,
    dispatched_at DATETIME NOT NULL,
    delivered_at DATETIME NULL,
    status ENUM('In Transit','Delivered') NOT NULL DEFAULT 'In Transit',
    FOREIGN KEY (request_id) REFERENCES requests(request_id),
    FOREIGN KEY (centre_id) REFERENCES relief_centres(centre_id)
);

-- Available stock per centre and item = received - reserved
-- (reservations are released from stock once dispatched, so we count all reservations)
CREATE OR REPLACE VIEW available_stock AS
SELECT s.centre_id, s.item_id,
       s.received - COALESCE(r.reserved, 0) AS available
FROM (SELECT centre_id, item_id, SUM(quantity) AS received
      FROM stock_entries GROUP BY centre_id, item_id) s
LEFT JOIN (SELECT centre_id, item_id, SUM(qty_reserved) AS reserved
           FROM reservations GROUP BY centre_id, item_id) r
  ON s.centre_id = r.centre_id AND s.item_id = r.item_id;
