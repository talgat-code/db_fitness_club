-- 1. Тарифы до 40 000 тг для частых тренировок
SELECT plan_name, visit_limit, price
FROM membership_plans
WHERE is_active = TRUE AND price <= 40000 AND (visit_limit >= 12 OR visit_limit IS NULL);

-- 2. Абонементы, которые начались в ноябре
SELECT membership_id, client_id, start_date, end_date, price
FROM memberships
WHERE start_date BETWEEN '2026-11-01' AND '2026-11-30'
ORDER BY start_date;

-- 3. Занятия начального и среднего уровня
SELECT class_name, level, duration_min
FROM class_types
WHERE level IN ('начальный', 'средний')
ORDER BY class_name;

-- 4. Занятия, в описании которых есть слово "кардио"
SELECT class_name, description
FROM class_types
WHERE description ILIKE '%кардио%';

-- 5. Неоплаченные абонементы
SELECT membership_id, client_id, price, payment_method
FROM memberships
WHERE paid_date IS NULL;

-- 6. Клиенты, которые указали дату рождения
SELECT full_name, phone, birth_date
FROM clients
WHERE birth_date IS NOT NULL
ORDER BY full_name;

-- 7. Вторая страница списка клиентов, по 5 на странице
SELECT client_id, full_name, phone
FROM clients
ORDER BY full_name
LIMIT 5 OFFSET 5;

-- 8. Цена одного дня в безлимитных тарифах
SELECT plan_name, price, duration_days, ROUND(price / duration_days, 2) AS price_per_day
FROM membership_plans
WHERE visit_limit IS NULL
ORDER BY price_per_day;

-- 9. Утренние и вечерние занятия в ноябре
SELECT session_id, starts_at,
CASE
    WHEN EXTRACT(HOUR FROM starts_at) < 12 THEN 'Утро'
    ELSE 'Вечер'
END AS day_part
FROM training_sessions
WHERE starts_at BETWEEN '2026-11-01' AND '2026-12-01'
ORDER BY starts_at;

-- 10. Данные клиентов для печати карт
SELECT UPPER(full_name) AS card_name, LENGTH(full_name) AS name_length,
REPLACE(phone, '+7', '8') AS phone,
TO_CHAR(birth_date, 'DD.MM.YYYY') AS birthday,
EXTRACT(YEAR FROM birth_date) AS birth_year
FROM clients
ORDER BY full_name;
