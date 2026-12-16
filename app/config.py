import os

DB = {
    "host": "127.0.0.1",
    "port": os.environ.get("PGPORT", "5432"),
    "dbname": "fitclub",
    "user": "fit_app",
    "password": "fitclub_demo",
}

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
