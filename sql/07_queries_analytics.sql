-- 19. Тарифы дороже средней цены купленного абонемента
SELECT plan_name, price
FROM membership_plans
WHERE price > (SELECT AVG(price) FROM memberships)
ORDER BY price;

-- 20. Занятия, на которые пришло больше людей, чем в среднем
WITH visits AS (
    SELECT session_id, COUNT(*) AS people
    FROM bookings
    WHERE status = 'attended'
    GROUP BY session_id
)
SELECT s.starts_at, ct.class_name, v.people
FROM visits v
JOIN training_sessions s ON v.session_id = s.session_id
JOIN class_types ct ON s.class_type_id = ct.class_type_id
WHERE v.people > (SELECT AVG(people) FROM visits)
ORDER BY v.people DESC, s.starts_at;

-- 21. Клиенты, которые купили абонемент 3 раза и больше
WITH purchases AS (
    SELECT client_id, COUNT(*) AS cnt, MIN(start_date) AS first_purchase, MAX(start_date) AS last_purchase
    FROM memberships
    WHERE status = 'active'
    GROUP BY client_id
)
SELECT c.full_name, p.cnt, p.first_purchase, p.last_purchase
FROM purchases p
JOIN clients c ON p.client_id = c.client_id
WHERE p.cnt >= 3
ORDER BY p.cnt DESC, c.full_name;

-- 22. Отклонение выручки каждого месяца от средней
WITH monthly AS (
    SELECT TO_CHAR(paid_date, 'YYYY-MM') AS month, SUM(price) AS revenue
    FROM memberships
    WHERE paid_date IS NOT NULL AND status = 'active'
    GROUP BY TO_CHAR(paid_date, 'YYYY-MM')
)
SELECT month, revenue, ROUND(revenue - (SELECT AVG(revenue) FROM monthly), 2) AS difference
FROM monthly
ORDER BY month;

-- 23. Кто ходил в сентябре, но не пришёл в декабре
SELECT full_name, phone
FROM clients
WHERE client_id IN (
    SELECT b.client_id
    FROM bookings b
    JOIN training_sessions s ON b.session_id = s.session_id
    WHERE b.status = 'attended' AND s.starts_at < '2026-10-01'
    EXCEPT
    SELECT b.client_id
    FROM bookings b
    JOIN training_sessions s ON b.session_id = s.session_id
    WHERE b.status = 'attended' AND s.starts_at >= '2026-12-01'
)
ORDER BY full_name;

-- 31. Общий список телефонов клиентов и тренеров
SELECT full_name, phone, 'Клиент' AS person FROM clients
UNION
SELECT full_name, phone, 'Тренер' FROM trainers
ORDER BY person, full_name;

-- 32. Кто покупал и "Старт 8", и "Стандарт 12"
SELECT client_id FROM memberships WHERE plan_id = 2
INTERSECT
SELECT client_id FROM memberships WHERE plan_id = 3
ORDER BY client_id;
