-- 11. Занятия в декабре: кто вёл и в каком зале
SELECT s.starts_at, ct.class_name, t.full_name AS trainer, h.hall_name
FROM training_sessions s
INNER JOIN class_types ct ON s.class_type_id = ct.class_type_id
INNER JOIN trainers t ON s.trainer_id = t.trainer_id
INNER JOIN halls h ON s.hall_id = h.hall_id
WHERE s.starts_at BETWEEN '2026-12-01' AND '2026-12-15'
ORDER BY s.starts_at;

-- 12. Виды занятий, которых ни разу не было в расписании
SELECT ct.class_name, ct.level
FROM class_types ct
LEFT JOIN training_sessions s ON ct.class_type_id = s.class_type_id
WHERE s.session_id IS NULL;

-- 13. Количество посещений каждого клиента
SELECT c.full_name, COUNT(b.session_id) AS visits,
MIN(b.booked_at) AS first_booking, MAX(b.booked_at) AS last_booking
FROM clients c
LEFT JOIN bookings b ON c.client_id = b.client_id AND b.status = 'attended'
GROUP BY c.client_id, c.full_name
ORDER BY visits DESC, c.full_name;

-- 14. Сколько абонементов продано по каждому тарифу
SELECT p.plan_name, COUNT(m.membership_id) AS sold, COALESCE(SUM(m.price), 0) AS total
FROM memberships m
RIGHT JOIN membership_plans p ON m.plan_id = p.plan_id
AND m.paid_date IS NOT NULL AND m.status = 'active'
GROUP BY p.plan_id, p.plan_name
ORDER BY total DESC, p.plan_name;

-- 15. Кто оформлял абонемент в сентябре, а кто в ноябре
WITH september AS (
    SELECT client_id, price
    FROM memberships
    WHERE start_date BETWEEN '2026-09-01' AND '2026-09-30'
),
november AS (
    SELECT client_id, price
    FROM memberships
    WHERE start_date BETWEEN '2026-11-01' AND '2026-11-30'
)
SELECT COALESCE(s.client_id, n.client_id) AS client_id,
s.price AS september_price, n.price AS november_price
FROM september s
FULL OUTER JOIN november n ON s.client_id = n.client_id
ORDER BY client_id;

-- 16. Цены тарифов со скидкой 10% и 20%
WITH discounts AS (
    SELECT 10 AS percent
    UNION ALL
    SELECT 20
)
SELECT p.plan_name, p.price, d.percent, ROUND(p.price * (100 - d.percent) / 100, 2) AS new_price
FROM membership_plans p
CROSS JOIN discounts d
WHERE p.is_active = TRUE
ORDER BY p.price, d.percent;

-- 17. Клиенты, которые заплатили больше 90 000 тг
SELECT c.full_name, COUNT(*) AS memberships_count,
SUM(m.price) AS total_paid, ROUND(AVG(m.price), 2) AS avg_price
FROM clients c
JOIN memberships m ON c.client_id = m.client_id
WHERE m.paid_date IS NOT NULL AND m.status = 'active'
GROUP BY c.client_id, c.full_name
HAVING SUM(m.price) > 90000
ORDER BY total_paid DESC;

-- 18. Сколько разных клиентов ходит к каждому тренеру
SELECT t.full_name AS trainer, COUNT(DISTINCT b.client_id) AS clients_count,
SUM(CASE WHEN b.status = 'attended' THEN 1 ELSE 0 END) AS visits,
SUM(CASE WHEN b.status = 'missed' THEN 1 ELSE 0 END) AS missed
FROM trainers t
JOIN training_sessions s ON t.trainer_id = s.trainer_id
JOIN bookings b ON s.session_id = b.session_id
GROUP BY t.trainer_id, t.full_name
ORDER BY visits DESC;
