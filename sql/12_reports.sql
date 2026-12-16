-- Продажи по месяцам
CREATE OR REPLACE VIEW report_monthly_sales AS
SELECT TO_CHAR(paid_date, 'YYYY-MM') AS month, COUNT(*) AS sold,
COUNT(DISTINCT client_id) AS clients_count,
SUM(price) AS revenue, ROUND(AVG(price), 2) AS avg_price
FROM memberships
WHERE paid_date IS NOT NULL AND status = 'active'
GROUP BY TO_CHAR(paid_date, 'YYYY-MM')
ORDER BY month;

-- Популярность занятий
CREATE OR REPLACE VIEW report_class_popularity AS
SELECT ct.class_name, COUNT(DISTINCT s.session_id) AS sessions_count, COUNT(b.client_id) AS visits,
ROUND(COUNT(b.client_id) * 1.0 / COUNT(DISTINCT s.session_id), 1) AS avg_people
FROM class_types ct
JOIN training_sessions s ON ct.class_type_id = s.class_type_id
LEFT JOIN bookings b ON s.session_id = b.session_id AND b.status = 'attended'
WHERE s.starts_at < NOW()
GROUP BY ct.class_type_id, ct.class_name
ORDER BY avg_people DESC, ct.class_name;

-- Группы клиентов по сумме оплат
CREATE OR REPLACE VIEW report_client_groups AS
WITH totals AS (
    SELECT c.client_id, COALESCE(SUM(m.price), 0) AS total_paid
    FROM clients c
    LEFT JOIN memberships m ON c.client_id = m.client_id AND m.paid_date IS NOT NULL AND m.status = 'active'
    GROUP BY c.client_id
)
SELECT
CASE
    WHEN total_paid >= 100000 THEN '1. Крупные (от 100 000 тг)'
    WHEN total_paid > 0 THEN '2. Обычные (до 100 000 тг)'
    ELSE '3. Ещё не платили'
END AS client_group,
COUNT(*) AS clients_count, SUM(total_paid) AS revenue
FROM totals
GROUP BY client_group
ORDER BY client_group;

GRANT SELECT ON report_monthly_sales, report_class_popularity, report_client_groups TO fit_admin;
