import os
import secrets
import threading
import webbrowser
from datetime import timedelta

import psycopg
from flask import Flask, abort, g, jsonify, render_template, request, session, url_for
from werkzeug.exceptions import HTTPException

import db
from config import DB, ON_VERCEL, PAYMENT_METHODS, SECRET_KEY, STATUS_NAMES
from views import admin, auth, client, dashboard, directories, home

WEEKDAYS = ("понедельник", "вторник", "среда", "четверг", "пятница", "суббота", "воскресенье")
ERRORS = {
    403: ("Доступ запрещён", "У вашей роли нет прав на этот раздел."),
    404: ("Страница не найдена", "Такой страницы нет, или она вам недоступна."),
}


def create_app():
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=SECRET_KEY,
        DB=DB,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SECURE=ON_VERCEL,
        SESSION_COOKIE_SAMESITE="Lax",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        MAX_CONTENT_LENGTH=256 * 1024,
    )
    app.teardown_appcontext(db.close_db)
    app.before_request(check_csrf)
    app.before_request(auth.load_user)

    for module in (home, auth, client, admin, directories, dashboard):
        app.register_blueprint(module.bp)

    register_template_helpers(app)
    register_error_handlers(app)
    return app


def check_csrf():
    if request.method != "POST":
        return
    expected = session.get("csrf", "")
    received = request.form.get("csrf_token", "")
    if not expected or not secrets.compare_digest(expected.encode(), received.encode()):
        abort(400, "Форма устарела. Обновите страницу и попробуйте ещё раз.")


def format_money(value):
    amount = f"{value:,.2f}".replace(",", "\u00a0").replace(".", ",").removesuffix(",00")
    return f"{amount}\u00a0₸"


def format_date(value):
    return value.strftime("%d.%m.%Y") if value else "—"


def format_datetime(value):
    return value.strftime("%d.%m.%Y %H:%M") if value else "—"


def format_weekday(value):
    return WEEKDAYS[value.weekday()]


def register_template_helpers(app):
    app.add_template_filter(format_money, "money")
    app.add_template_filter(format_date, "date")
    app.add_template_filter(format_datetime, "dt")
    app.add_template_filter(format_weekday, "weekday")

    @app.template_global()
    def photo(folder, number):
        path = f"img/{folder}/{number}.jpg"
        if not os.path.exists(os.path.join(app.static_folder, path)):
            path = "img/gym.jpg"
        return url_for("static", filename=path)

    @app.context_processor
    def common_variables():
        session.setdefault("csrf", secrets.token_hex(16))
        return {
            "user": g.get("user"),
            "csrf_token": session["csrf"],
            "STATUS": STATUS_NAMES,
            "METHOD": PAYMENT_METHODS,
        }


def error_page(code, title, text):
    if request.path.endswith("/data"):
        return jsonify(error=text), code
    return render_template("error.html", code=code, title=title, text=text), code


def register_error_handlers(app):
    @app.errorhandler(psycopg.OperationalError)
    def database_unavailable(error):
        app.logger.error("База данных недоступна: %s", error)
        text = "Не удалось подключиться к PostgreSQL. Проверьте, что сервер запущен, и обновите страницу."
        return error_page(503, "База данных недоступна", text)

    @app.errorhandler(psycopg.DataError)
    def invalid_data(error):
        app.logger.warning("Некорректные данные: %s", error)
        return error_page(400, "Некорректные данные", "Проверьте введённые значения.")

    @app.errorhandler(HTTPException)
    def http_error(error):
        title, text = ERRORS.get(error.code, ("Запрос не выполнен", error.description))
        return error_page(error.code, title, text)

    @app.errorhandler(Exception)
    def unexpected_error(error):
        app.logger.exception("Непредвиденная ошибка", exc_info=error)
        return error_page(500, "Что-то пошло не так", "Действие не выполнено. Попробуйте ещё раз.")


app = create_app()

if __name__ == "__main__":
    if "NO_BROWSER" not in os.environ:
        threading.Timer(1.5, webbrowser.open, ["http://127.0.0.1:5000"]).start()
    app.run(host="127.0.0.1", port=5000, load_dotenv=False)
