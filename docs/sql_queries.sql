-- =====================================================================================
-- PawPoint: SQL queries for DB Browser for SQLite
-- Database file: db.sqlite3 (the same file Django uses)
--
-- HOW TO USE
--   1. Close the Django server, then open db.sqlite3 in DB Browser for SQLite (File > Open Database).
--   2. FIRST make a backup copy of db.sqlite3 (File Explorer: copy and paste the file).
--   3. Open the "Execute SQL" tab. Paste ONE query at a time, or select it and press Ctrl+Return,
--      then take a screenshot of the query and its result grid.
--   4. Do not change the structure of Django tables here. Use Django migrations for that.
--
-- TABLES (Django names):
--   auth_user            login accounts            (Django system table)
--   clinic_pet           pets                      (owner_id    -> auth_user.id)
--   clinic_vet           vets
--   clinic_service       services and fees
--   clinic_vetservice    junction table vet <-> service
--   clinic_appointment   appointments              (pet_id -> clinic_pet.id, service_id -> clinic_service.id,
--                                                   vet_id -> clinic_vet.id, may be NULL)
--   clinic_document      uploaded files            (user_id     -> auth_user.id)
-- =====================================================================================


-- ---------- Q1. SELECT: retrieve all records from a table ----------
-- Purpose: list every service the clinic offers.
SELECT * FROM clinic_service;


-- ---------- Q2. WHERE: filter records using a condition ----------
-- Purpose: find the services that cost more than 1000 rupees.
SELECT name, category, fee
FROM clinic_service
WHERE fee > 1000;


-- ---------- Q3. ORDER BY and DISTINCT ----------
-- Purpose: show the unique service categories, then all services from dearest to cheapest.
SELECT DISTINCT category FROM clinic_service ORDER BY category;

SELECT name, fee FROM clinic_service ORDER BY fee DESC;


-- ---------- Q4. Aggregate functions: COUNT, MIN, MAX, AVG, SUM ----------
-- Purpose: summarise the fee list.
SELECT COUNT(*)           AS total_services,
       MIN(fee)           AS cheapest,
       MAX(fee)           AS dearest,
       ROUND(AVG(fee), 2) AS average_fee,
       SUM(fee)           AS all_fees_added
FROM clinic_service;


-- ---------- Q5. GROUP BY: summarise records by category ----------
-- Purpose: how many services and what average fee in each category.
SELECT category, COUNT(*) AS services, ROUND(AVG(fee), 2) AS average_fee
FROM clinic_service
GROUP BY category;

-- Purpose: how many appointments are in each status.
SELECT status, COUNT(*) AS appointments
FROM clinic_appointment
GROUP BY status;


-- ---------- Q6. HAVING: filter grouped results ----------
-- Purpose: pets that have had two or more appointments.
SELECT p.name AS pet, COUNT(a.id) AS appointments
FROM clinic_pet p
JOIN clinic_appointment a ON a.pet_id = p.id
GROUP BY p.id, p.name
HAVING COUNT(a.id) >= 2;


-- ---------- Q7. INNER JOIN: related records from two tables ----------
-- Purpose: each appointment with the name of its pet.
SELECT a.id AS appointment, p.name AS pet, a.visit_date, a.visit_time, a.status
FROM clinic_appointment a
INNER JOIN clinic_pet p ON p.id = a.pet_id
ORDER BY a.visit_date, a.visit_time;


-- ---------- Q8. JOIN of 3 tables (and a 4th: the owner) ----------
-- Purpose: appointment + pet + service, with the fee.
SELECT a.id AS appointment, p.name AS pet, s.name AS service, s.fee, a.visit_date
FROM clinic_appointment a
JOIN clinic_pet     p ON p.id = a.pet_id
JOIN clinic_service s ON s.id = a.service_id
ORDER BY a.visit_date;

-- Same query, also showing which user owns the pet (4 tables).
SELECT u.username AS owner, p.name AS pet, s.name AS service, a.visit_date, a.status
FROM clinic_appointment a
JOIN clinic_pet     p ON p.id = a.pet_id
JOIN auth_user      u ON u.id = p.owner_id
JOIN clinic_service s ON s.id = a.service_id
ORDER BY u.username, a.visit_date;


-- ---------- Q9. LEFT JOIN: find unmatched records ----------
-- Purpose: services that have never been booked.
SELECT s.name AS service, s.category, s.fee
FROM clinic_service s
LEFT JOIN clinic_appointment a ON a.service_id = s.id
WHERE a.id IS NULL;

-- Purpose: users who have not added a pet yet.
SELECT u.username
FROM auth_user u
LEFT JOIN clinic_pet p ON p.owner_id = u.id
WHERE p.id IS NULL;


-- ---------- Q10. Subquery: a nested SELECT ----------
-- Purpose: services that cost more than the average fee.
SELECT name, fee
FROM clinic_service
WHERE fee > (SELECT AVG(fee) FROM clinic_service)
ORDER BY fee DESC;

-- Purpose: pets that have at least one appointment still booked.
SELECT name, species
FROM clinic_pet
WHERE id IN (SELECT pet_id FROM clinic_appointment WHERE status = 'Booked');


-- ---------- Q11. INSERT a test record and verify it ----------
-- Purpose: add one test appointment for the pet named buffi (change the name to a pet in YOUR data).
-- created_at, notes and contact_phone are NOT NULL, so they are supplied here.
INSERT INTO clinic_appointment
       (pet_id, service_id, vet_id, visit_date, visit_time, status, contact_phone, notes, reminders, created_at)
VALUES ((SELECT id FROM clinic_pet     WHERE name = 'buffi'           LIMIT 1),
        (SELECT id FROM clinic_service WHERE name = 'General check-up' LIMIT 1),
        NULL, '2026-12-01', '10:00:00', 'Booked', '9876543210', 'SQL test record', 1, datetime('now'));

-- verify
SELECT * FROM clinic_appointment WHERE notes = 'SQL test record';


-- ---------- Q12. UPDATE and DELETE test data, and verify ----------
-- Purpose: cancel the test record.
UPDATE clinic_appointment
SET status = 'Cancelled', notes = 'SQL test record (cancelled)'
WHERE notes = 'SQL test record';

-- verify
SELECT id, status, notes FROM clinic_appointment WHERE notes LIKE 'SQL test record%';

-- Purpose: remove the test record.
DELETE FROM clinic_appointment WHERE notes = 'SQL test record (cancelled)';

-- verify (should return no rows)
SELECT * FROM clinic_appointment WHERE notes LIKE 'SQL test record%';


-- =====================================================================================
-- EXTRA QUERIES
-- =====================================================================================

-- ---------- Q13. Many-to-many through the junction table ----------
-- Purpose: which services does each vet perform, and with how many years of experience.
SELECT v.name AS vet, s.name AS service, vs.years_experience
FROM clinic_vet v
JOIN clinic_vetservice vs ON vs.vet_id = v.id
JOIN clinic_service    s  ON s.id = vs.service_id
ORDER BY v.name, s.name;

-- Purpose: the services of each vet on one line.
SELECT v.name AS vet, GROUP_CONCAT(s.name, ', ') AS services
FROM clinic_vet v
JOIN clinic_vetservice vs ON vs.vet_id = v.id
JOIN clinic_service    s  ON s.id = vs.service_id
GROUP BY v.id, v.name;

-- ---------- Q14. Revenue from completed appointments, by service ----------
SELECT s.name AS service, COUNT(*) AS visits, SUM(s.fee) AS revenue
FROM clinic_appointment a
JOIN clinic_service s ON s.id = a.service_id
WHERE a.status = 'Completed'
GROUP BY s.id, s.name
ORDER BY revenue DESC;

-- ---------- Q15. Constraints at work (each of these is EXPECTED to fail with an error) ----------
-- CHECK: a negative fee is not allowed.
INSERT INTO clinic_service (name, category, suitable_for, fee, duration_minutes)
VALUES ('Test service', 'Grooming', 'Dogs', -50, 30);

-- UNIQUE: two services cannot have the same name.
INSERT INTO clinic_service (name, category, suitable_for, fee, duration_minutes)
VALUES ('Dental scaling', 'Health care', 'Dogs', 100, 30);

-- FOREIGN KEY: an appointment must point to a pet that exists. Django's foreign keys are DEFERRED, so DB Browser
-- reports this error when you press Write Changes (Ctrl+S), not when the statement runs. Press Revert Changes afterwards.
INSERT INTO clinic_appointment
       (pet_id, service_id, vet_id, visit_date, visit_time, contact_phone, notes, created_at)
VALUES (9999, 1, NULL, '2026-12-01', '10:00:00', '9876543210', '', datetime('now'));

-- UNIQUE on two columns: the same vet cannot be booked twice at the same date and time while the booking is active.
-- (This copies an existing Booked appointment that has a vet, so the new row clashes with it.)
INSERT INTO clinic_appointment (pet_id, service_id, vet_id, visit_date, visit_time, contact_phone, notes, created_at)
SELECT pet_id, service_id, vet_id, visit_date, visit_time, contact_phone, '', datetime('now')
FROM clinic_appointment WHERE vet_id IS NOT NULL AND status = 'Booked' LIMIT 1;

-- NOT NULL: a pet must have a name.
INSERT INTO clinic_pet (name, species, breed, sex, owner_id) VALUES (NULL, 'Dog', '', '', 1);

-- DEFAULT: leave out status and reminders; the database fills in 'Booked' and 1 by itself. (The test row is deleted again.)
INSERT INTO clinic_appointment (pet_id, service_id, vet_id, visit_date, visit_time, contact_phone, notes, created_at)
VALUES ((SELECT id FROM clinic_pet LIMIT 1), (SELECT id FROM clinic_service LIMIT 1), NULL,
        '2026-12-02', '11:00:00', '9876543210', 'DEFAULT test', datetime('now'));

SELECT status, reminders FROM clinic_appointment WHERE notes = 'DEFAULT test';

DELETE FROM clinic_appointment WHERE notes = 'DEFAULT test';

-- ---------- Q16. DDL with temporary objects (nothing is saved in db.sqlite3) ----------
CREATE TEMP VIEW booked_appointments AS
SELECT a.id, p.name AS pet, s.name AS service, a.visit_date
FROM clinic_appointment a
JOIN clinic_pet p     ON p.id = a.pet_id
JOIN clinic_service s ON s.id = a.service_id
WHERE a.status = 'Booked';

SELECT * FROM booked_appointments;

DROP VIEW booked_appointments;

CREATE TEMP TABLE price_changes (service_id INTEGER, old_fee REAL, new_fee REAL);
INSERT INTO price_changes SELECT id, fee, fee * 1.10 FROM clinic_service WHERE category = 'Grooming';
SELECT * FROM price_changes;
DROP TABLE price_changes;

-- ---------- Q17. Transaction: try an UPDATE, then undo it ----------
BEGIN;
UPDATE clinic_service SET fee = fee * 2;
SELECT name, fee FROM clinic_service;      -- fees are doubled inside the transaction
ROLLBACK;
SELECT name, fee FROM clinic_service;      -- back to the original fees


-- ---------- Q18. The conditional UNIQUE rule: a Cancelled booking frees the slot ----------
-- Purpose: appointments 8 and 9 use the same vet, date and time. This is allowed because #8 is Cancelled;
-- the rule is UNIQUE (vet_id, visit_date, visit_time) WHERE status <> 'Cancelled'.
SELECT id, vet_id, visit_date, visit_time, status
FROM clinic_appointment
WHERE vet_id = 1 AND visit_date = '2026-11-26' AND visit_time = '12:00:00';

-- The partial index Django created for this rule:
SELECT name, sql FROM sqlite_master WHERE type = 'index' AND name = 'uq_vet_slot';
