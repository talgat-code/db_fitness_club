-- Свободные места на занятии
CREATE OR REPLACE FUNCTION get_free_places(p_session_id INTEGER)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_capacity INTEGER;
    v_booked INTEGER;
BEGIN
    SELECT h.capacity INTO v_capacity
    FROM training_sessions s
    JOIN halls h ON s.hall_id = h.hall_id
    WHERE s.session_id = p_session_id;

    SELECT COUNT(*) INTO v_booked
    FROM bookings
    WHERE session_id = p_session_id AND status <> 'cancelled';

    RETURN v_capacity - v_booked;
END;
$$;

-- Оставшиеся посещения по абонементу
CREATE OR REPLACE FUNCTION get_visits_left(p_membership_id INTEGER)
RETURNS INTEGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_limit INTEGER;
    v_used INTEGER;
BEGIN
    SELECT p.visit_limit INTO v_limit
    FROM memberships m
    JOIN membership_plans p ON m.plan_id = p.plan_id
    WHERE m.membership_id = p_membership_id;

    SELECT COUNT(*) INTO v_used
    FROM bookings
    WHERE membership_id = p_membership_id AND status <> 'cancelled';

    RETURN v_limit - v_used;
END;
$$;

-- Проверка перед записью на занятие
CREATE OR REPLACE FUNCTION check_booking()
RETURNS TRIGGER
LANGUAGE plpgsql
AS $$
DECLARE
    v_starts_at TIMESTAMP;
BEGIN
    SELECT starts_at INTO v_starts_at
    FROM training_sessions
    WHERE session_id = NEW.session_id;

    IF v_starts_at < NOW() THEN
        RAISE EXCEPTION 'Занятие уже началось, записаться нельзя';
    END IF;

    IF get_free_places(NEW.session_id) <= 0 THEN
        RAISE EXCEPTION 'Свободных мест нет';
    END IF;

    RETURN NEW;
END;
$$;

CREATE OR REPLACE TRIGGER booking_before_insert
BEFORE INSERT ON bookings
FOR EACH ROW EXECUTE FUNCTION check_booking();

-- Запись клиента на занятие
CREATE OR REPLACE PROCEDURE book_session(p_client_id INTEGER, p_session_id INTEGER)
LANGUAGE plpgsql
AS $$
DECLARE
    v_date DATE;
    v_membership_id INTEGER;
BEGIN
    SELECT starts_at INTO v_date
    FROM training_sessions
    WHERE session_id = p_session_id;

    SELECT membership_id INTO v_membership_id
    FROM memberships
    WHERE client_id = p_client_id
    AND status = 'active'
    AND paid_date IS NOT NULL
    AND v_date BETWEEN start_date AND end_date
    AND COALESCE(get_visits_left(membership_id), 1) > 0
    ORDER BY end_date
    LIMIT 1;

    IF v_membership_id IS NULL THEN
        RAISE EXCEPTION 'Нет оплаченного абонемента на дату занятия';
    END IF;

    DELETE FROM bookings
    WHERE session_id = p_session_id AND client_id = p_client_id AND status = 'cancelled';

    INSERT INTO bookings (session_id, client_id, membership_id)
    VALUES (p_session_id, p_client_id, v_membership_id);
END;
$$;

-- Покупка абонемента
CREATE OR REPLACE PROCEDURE buy_membership(p_client_id INTEGER, p_plan_id INTEGER, p_method VARCHAR)
LANGUAGE plpgsql
AS $$
DECLARE
    v_price NUMERIC(10,2);
    v_days INTEGER;
    v_paid_date DATE := CURRENT_DATE;
BEGIN
    SELECT price, duration_days INTO v_price, v_days
    FROM membership_plans
    WHERE plan_id = p_plan_id AND is_active = TRUE;

    IF v_price IS NULL THEN
        RAISE EXCEPTION 'Этот тариф не продаётся';
    END IF;

    IF p_method = 'cash' THEN
        v_paid_date := NULL;
    END IF;

    INSERT INTO memberships (client_id, plan_id, end_date, price, payment_method, paid_date)
    VALUES (p_client_id, p_plan_id, CURRENT_DATE + v_days - 1, v_price, p_method, v_paid_date);
END;
$$;
