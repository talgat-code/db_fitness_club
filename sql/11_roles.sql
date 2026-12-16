DROP ROLE IF EXISTS fit_app;
DROP ROLE IF EXISTS fit_admin;
DROP ROLE IF EXISTS fit_client;

CREATE ROLE fit_admin;
CREATE ROLE fit_client;
CREATE ROLE fit_app LOGIN NOINHERIT PASSWORD 'fitclub_demo';
GRANT fit_admin, fit_client TO fit_app;

-- fit_app: сайт до входа пользователя
GRANT SELECT ON users, clients TO fit_app;
GRANT INSERT (email, password_hash) ON users TO fit_app;
GRANT INSERT ON clients TO fit_app;
GRANT SELECT ON trainers, halls, class_types, membership_plans, training_sessions TO fit_app;

-- fit_admin: администратор
GRANT SELECT, INSERT, UPDATE, DELETE ON trainers, halls, class_types, membership_plans, training_sessions TO fit_admin;
GRANT SELECT, UPDATE ON memberships, bookings TO fit_admin;
GRANT SELECT ON clients TO fit_admin;
GRANT SELECT (user_id, email, role) ON users TO fit_admin;

-- fit_client: клиент
GRANT SELECT ON trainers, halls, class_types, membership_plans, training_sessions TO fit_client;
GRANT SELECT, INSERT ON memberships TO fit_client;
GRANT SELECT, INSERT, DELETE ON bookings TO fit_client;
GRANT UPDATE (status) ON bookings TO fit_client;
GRANT SELECT ON clients TO fit_client;
GRANT UPDATE (full_name, phone, birth_date) ON clients TO fit_client;

GRANT DELETE ON memberships TO fit_admin;
REVOKE DELETE ON memberships FROM fit_admin;
