USE relief_db;

INSERT INTO relief_centres (name, location, contact) VALUES
('Nizamabad Central Relief Camp', 'Nizamabad', '9000000001'),
('Armoor Relief Centre', 'Armoor', '9000000002'),
('Bodhan Relief Centre', 'Bodhan', '9000000003');

INSERT INTO affected_locations (name, district, population_affected) VALUES
('Village A', 'Nizamabad', 1200),
('Village B', 'Nizamabad', 800),
('Village C', 'Kamareddy', 2500),
('Village D', 'Nirmal', 400);

INSERT INTO donors (name, donor_type, contact) VALUES
('Local Rotary Club', 'NGO', '9100000001'),
('Green Mart Pvt Ltd', 'Company', '9100000002'),
('District Collectorate', 'Government', '9100000003'),
('Ravi Kumar', 'Individual', '9100000004');

INSERT IGNORE INTO items (name, category, unit) VALUES
('Rice 25kg bag', 'Food', 'bag'),
('Drinking water 1L', 'Water', 'bottle'),
('First aid kit', 'Medical', 'kit'),
('Tarpaulin sheet', 'Shelter', 'piece'),
('Blanket', 'Clothing', 'piece'),
('Hygiene kit', 'Hygiene', 'kit');

INSERT INTO stock_entries (donor_id, item_id, centre_id, quantity, date_received) VALUES
(1, 1, 1, 200, '2026-12-01'),
(2, 2, 1, 5000, '2026-12-01'),
(3, 3, 1, 150, '2026-12-02'),
(3, 4, 2, 300, '2026-12-02'),
(4, 5, 2, 120, '2026-12-03'),
(2, 6, 3, 250, '2026-12-03'),
(1, 1, 3, 100, '2026-12-04');
