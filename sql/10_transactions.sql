-- COMMIT
BEGIN;
CALL buy_membership(13, 3, 'kaspi');
CALL book_session(13, 42);
COMMIT;

SELECT * FROM bookings WHERE client_id = 13;

-- ROLLBACK
BEGIN;
UPDATE membership_plans SET price = price * 2;
SELECT plan_name, price FROM membership_plans;
ROLLBACK;

SELECT plan_name, price FROM membership_plans;

-- SAVEPOINT
BEGIN;
UPDATE halls SET capacity = 9 WHERE hall_id = 1;
SAVEPOINT first_step;
UPDATE halls SET capacity = 99 WHERE hall_id = 2;
ROLLBACK TO SAVEPOINT first_step;

SELECT hall_name, capacity FROM halls ORDER BY hall_id;
ROLLBACK;
