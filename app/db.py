import psycopg
from flask import current_app, g
from psycopg.rows import dict_row

# m - псевдоним таблицы memberships в запросе
MEMBERSHIP_STATE = """CASE
                WHEN m.status = 'cancelled' THEN 'Отменён'
                WHEN m.paid_date IS NULL THEN 'Ждёт оплаты'
                WHEN m.end_date < CURRENT_DATE THEN 'Закончился'
                WHEN get_visits_left(m.membership_id) <= 0 THEN 'Посещения закончились'
                ELSE 'Действует'
            END"""


def get_db():
    if "db" not in g:
        g.db = psycopg.connect(
            **current_app.config["DB"],
            connect_timeout=4,
            autocommit=True,
            row_factory=dict_row,
        )
        g.db.execute("SET ROLE fit_app")
    return g.db


def close_db(_error=None):
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def set_role(role):
    get_db().execute("SET ROLE fit_admin" if role == "admin" else "SET ROLE fit_client")


def query(sql, params=None):
    return get_db().execute(sql, params).fetchall()


def query_one(sql, params=None):
    return get_db().execute(sql, params).fetchone()


def execute(sql, params=None):
    return get_db().execute(sql, params).rowcount


def like(text):
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"
