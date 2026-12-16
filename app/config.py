import hashlib
import os
import secrets

from psycopg.conninfo import conninfo_to_dict

CLOUD_DB_URL = os.environ.get("DATABASE_URL_UNPOOLED")
LOCAL_DB_URL = f"postgresql://fit_app:fitclub_demo@127.0.0.1:{os.environ.get('PGPORT', '5432')}/fitclub"

if CLOUD_DB_URL:
    DB = conninfo_to_dict(CLOUD_DB_URL, dbname="fitclub")
    SECRET_KEY = hashlib.sha256(f"session {CLOUD_DB_URL}".encode()).hexdigest()
else:
    DB = conninfo_to_dict(LOCAL_DB_URL)
    SECRET_KEY = secrets.token_hex(32)
ON_VERCEL = "VERCEL" in os.environ

STATUS_NAMES = {
    "booked": "Запланировано",
    "attended": "Посещено",
    "missed": "Пропущено",
    "cancelled": "Отменено",
}

PAYMENT_METHODS = {
    "card": "Банковская карта",
    "kaspi": "Kaspi",
    "cash": "Наличные на ресепшен",
}

LEVELS = ("начальный", "средний", "высокий")
