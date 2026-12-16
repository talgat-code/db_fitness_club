-- 24. Посещения по уровням и занятиям с итогами
SELECT COALESCE(ct.level, 'ВСЕГО') AS level,
COALESCE(ct.class_name, 'Итого') AS class_name,
COUNT(*) AS visits
FROM bookings b
JOIN training_sessions s ON b.session_id = s.session_id
JOIN class_types ct ON s.class_type_id = ct.class_type_id
WHERE b.status = 'attended'
GROUP BY ROLLUP (ct.level, ct.class_name)
ORDER BY ct.level, ct.class_name;

-- 25. Выручка по месяцам и способам оплаты
WITH sales AS (
    SELECT TO_CHAR(paid_date, 'YYYY-MM') AS month, payment_method, price
    FROM memberships
    WHERE paid_date IS NOT NULL AND status = 'active'
)
SELECT COALESCE(month, 'ВСЕГО') AS month,
COALESCE(payment_method, 'Итого') AS payment_method,
SUM(price) AS revenue
FROM sales
GROUP BY ROLLUP (month, payment_method)
ORDER BY sales.month, sales.payment_method;

-- 26. Сколько занятий провёл каждый тренер в каждом зале
SELECT COALESCE(h.hall_name, 'ВСЕГО') AS hall,
COALESCE(t.full_name, 'Итого') AS trainer,
COUNT(*) AS sessions_count
FROM training_sessions s
JOIN halls h ON s.hall_id = h.hall_id
JOIN trainers t ON s.trainer_id = t.trainer_id
WHERE s.starts_at < '2026-12-15'
GROUP BY ROLLUP (h.hall_name, t.full_name)
ORDER BY h.hall_name, t.full_name;

-- 27. Записи по уровню занятия и статусу
SELECT COALESCE(ct.level, 'Все уровни') AS level,
COALESCE(b.status, 'Все статусы') AS status,
COUNT(*) AS bookings_count
FROM bookings b
JOIN training_sessions s ON b.session_id = s.session_id
JOIN class_types ct ON s.class_type_id = ct.class_type_id
WHERE s.starts_at < '2026-12-15'
GROUP BY CUBE (ct.level, b.status)
ORDER BY ct.level, b.status;

-- 28. Посещения по месяцам и времени суток
WITH visits AS (
    SELECT TO_CHAR(s.starts_at, 'YYYY-MM') AS month,
    CASE WHEN EXTRACT(HOUR FROM s.starts_at) < 12 THEN 'Утро' ELSE 'Вечер' END AS day_part
    FROM bookings b
    JOIN training_sessions s ON b.session_id = s.session_id
    WHERE b.status = 'attended'
)
SELECT COALESCE(month, 'Все месяцы') AS month,
COALESCE(day_part, 'Весь день') AS day_part,
COUNT(*) AS visits_count
FROM visits
GROUP BY CUBE (month, day_part)
ORDER BY visits.month, visits.day_part;

-- 29. Посещения отдельно по тренерам и отдельно по залам
SELECT t.full_name AS trainer, h.hall_name AS hall, COUNT(*) AS visits
FROM bookings b
JOIN training_sessions s ON b.session_id = s.session_id
JOIN trainers t ON s.trainer_id = t.trainer_id
JOIN halls h ON s.hall_id = h.hall_id
WHERE b.status = 'attended'
GROUP BY GROUPING SETS ((t.full_name), (h.hall_name), ())
ORDER BY t.full_name, h.hall_name;

-- 30. Полученные и ожидаемые деньги по способам оплаты и по тарифам
SELECT m.payment_method, p.plan_name,
SUM(CASE WHEN m.paid_date IS NOT NULL THEN m.price ELSE 0 END) AS received,
SUM(CASE WHEN m.paid_date IS NULL THEN m.price ELSE 0 END) AS expected
FROM memberships m
JOIN membership_plans p ON m.plan_id = p.plan_id
WHERE m.status = 'active'
GROUP BY GROUPING SETS ((m.payment_method), (p.plan_name), ())
ORDER BY m.payment_method, p.plan_name;
