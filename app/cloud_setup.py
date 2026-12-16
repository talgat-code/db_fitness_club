import re
import secrets
from pathlib import Path

import psycopg

from config import CLOUD_DB_URL, DB

SQL = Path(__file__).resolve().parent.parent / "sql"
FILES = (
    "02_tables.sql",
    "03_data.sql",
    "04_alter_update_delete.sql",
    "09_functions_trigger.sql",
    "11_roles.sql",
    "12_reports.sql",
)
ADMIN_PASSWORD_HASH = (
    "scrypt:32768:8:1$M6LipZMrcyoBsFV7$706f83baac1f982abdbdee21d9fb7332405f8095ab6a50905001be40719b67d51f3dfbe2083aa0ba010c88fc4c38fec2598a8ea37764158d51f22c65ad14f0ee"
)


def read_sql(name):
    return (SQL / name).read_text(encoding="utf-8")


def create_database():
    with psycopg.connect(CLOUD_DB_URL, autocommit=True) as conn:
        if conn.execute("SELECT 1 FROM pg_database WHERE datname = 'fitclub'").fetchone():
            return
        for statement in read_sql("01_create_database.sql").split(";"):
            if statement.strip():
                conn.execute(statement)


def fill_database():
    with psycopg.connect(**DB) as conn:
        if conn.execute("SELECT to_regclass('users')").fetchone()[0]:
            print("База уже заполнена")
            return
        conn.execute("SET timezone TO 'Asia/Almaty'")
        for name in FILES:
            sql = read_sql(name)
            if name == "11_roles.sql":
                sql = re.sub(r"PASSWORD '[^']+'", f"PASSWORD '{secrets.token_urlsafe(24)}'", sql)
            conn.execute(sql)
        conn.execute("GRANT fit_app TO CURRENT_USER")
        conn.execute("UPDATE users SET password_hash = %s WHERE role = 'admin'", (ADMIN_PASSWORD_HASH,))
        conn.execute("ALTER DATABASE fitclub SET timezone TO 'Asia/Almaty'")
        print("База заполнена")


if CLOUD_DB_URL:
    create_database()
    fill_database()
else:
    print("DATABASE_URL_UNPOOLED не задана, база не создаётся")
