CREATE TABLE users (
    user_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    email VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'client' CHECK (role IN ('admin', 'client'))
);

CREATE TABLE clients (
    client_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    user_id INTEGER NOT NULL UNIQUE REFERENCES users(user_id),
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL UNIQUE,
    birth_date DATE
);

CREATE TABLE trainers (
    trainer_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    phone VARCHAR(20) NOT NULL UNIQUE,
    specialization VARCHAR(100) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE halls (
    hall_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    hall_name VARCHAR(50) NOT NULL UNIQUE,
    capacity INTEGER NOT NULL CHECK (capacity > 0)
);

CREATE TABLE class_types (
    class_type_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    class_name VARCHAR(50) NOT NULL UNIQUE,
    level VARCHAR(20) NOT NULL CHECK (level IN ('начальный', 'средний', 'высокий')),
    duration_min INTEGER NOT NULL DEFAULT 60 CHECK (duration_min > 0),
    description VARCHAR(200)
);

-- visit_limit NULL: без ограничения
CREATE TABLE membership_plans (
    plan_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    plan_name VARCHAR(50) NOT NULL UNIQUE,
    duration_days INTEGER NOT NULL CHECK (duration_days > 0),
    visit_limit INTEGER CHECK (visit_limit > 0),
    price NUMERIC(10,2) NOT NULL CHECK (price > 0),
    is_active BOOLEAN NOT NULL DEFAULT TRUE
);

-- paid_date NULL: ещё не оплачен
CREATE TABLE memberships (
    membership_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    client_id INTEGER NOT NULL REFERENCES clients(client_id),
    plan_id INTEGER NOT NULL REFERENCES membership_plans(plan_id),
    start_date DATE NOT NULL DEFAULT CURRENT_DATE,
    end_date DATE NOT NULL,
    price NUMERIC(10,2) NOT NULL CHECK (price > 0),
    payment_method VARCHAR(20) NOT NULL CHECK (payment_method IN ('card', 'kaspi', 'cash')),
    paid_date DATE,
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'cancelled')),
    CHECK (end_date >= start_date)
);

CREATE TABLE training_sessions (
    session_id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    class_type_id INTEGER NOT NULL REFERENCES class_types(class_type_id),
    trainer_id INTEGER NOT NULL REFERENCES trainers(trainer_id),
    hall_id INTEGER NOT NULL REFERENCES halls(hall_id),
    starts_at TIMESTAMP NOT NULL,
    UNIQUE (trainer_id, starts_at),
    UNIQUE (hall_id, starts_at)
);

CREATE TABLE bookings (
    session_id INTEGER NOT NULL REFERENCES training_sessions(session_id),
    client_id INTEGER NOT NULL REFERENCES clients(client_id),
    membership_id INTEGER NOT NULL REFERENCES memberships(membership_id),
    status VARCHAR(20) NOT NULL DEFAULT 'booked' CHECK (status IN ('booked', 'attended', 'missed', 'cancelled')),
    booked_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (session_id, client_id)
);
