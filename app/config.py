import os
import secrets

from psycopg.conninfo import conninfo_to_dict

LOCAL_DB_URL = f"postgresql://fit_app:fitclub_demo@127.0.0.1:{os.environ.get('PGPORT', '5432')}/fitclub"

DB = conninfo_to_dict(os.environ.get("DB_URL", LOCAL_DB_URL))
SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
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
