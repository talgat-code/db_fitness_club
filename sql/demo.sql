-- 1. Записи клиентов
SELECT * FROM bookings LIMIT 10;

-- 2. Занятия, которых не было в расписании
SELECT ct.class_name, ct.level
FROM class_types ct
LEFT JOIN training_sessions s ON ct.class_type_id = s.class_type_id
WHERE s.session_id IS NULL;

-- 3. Клиенты, которые заплатили больше 90 000 тг
SELECT c.full_name, SUM(m.price) AS total_paid
FROM clients c
JOIN memberships m ON c.client_id = m.client_id
WHERE m.paid_date IS NOT NULL AND m.status = 'active'
GROUP BY c.client_id, c.full_name
HAVING SUM(m.price) > 90000
ORDER BY total_paid DESC;

-- 4. Посещения с итогами
SELECT COALESCE(ct.level, 'ВСЕГО') AS level,
COALESCE(ct.class_name, 'Итого') AS class_name,
COUNT(*) AS visits
FROM bookings b
JOIN training_sessions s ON b.session_id = s.session_id
JOIN class_types ct ON s.class_type_id = ct.class_type_id
WHERE b.status = 'attended'
GROUP BY ROLLUP (ct.level, ct.class_name)
ORDER BY ct.level, ct.class_name;

-- 5. Функция
SELECT get_free_places(42);

-- 6. Процедуры и транзакция
BEGIN;
CALL buy_membership(13, 3, 'kaspi');
CALL book_session(13, 42);
COMMIT;

SELECT * FROM bookings WHERE client_id = 13;
SELECT get_free_places(42);

-- 7. Триггер: ошибка, занятие уже прошло
INSERT INTO bookings (session_id, client_id, membership_id) VALUES (1, 13, 1);

-- 8. ROLLBACK
BEGIN;
UPDATE membership_plans SET price = price * 2;
SELECT plan_name, price FROM membership_plans;
ROLLBACK;
SELECT plan_name, price FROM membership_plans;

-- 9. Права: ошибка, клиент не может менять цены
SET ROLE fit_client;
SELECT plan_name, price FROM membership_plans;
UPDATE membership_plans SET price = 1;
RESET ROLE;

-- 10. Отчёты
SELECT * FROM report_monthly_sales;
SELECT * FROM report_class_popularity;
SELECT * FROM report_client_groups;
