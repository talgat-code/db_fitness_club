import psycopg
from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

import db
import forms

bp = Blueprint("auth", __name__)


def load_user():
    g.user = None
    if request.endpoint == "static" or "user_id" not in session:
        return

    g.user = db.query_one("""
        SELECT u.user_id, u.email, u.role, c.client_id, c.full_name
        FROM users u
        LEFT JOIN clients c ON u.user_id = c.user_id
        WHERE u.user_id = %s AND u.email = %s
    """, (session["user_id"], session.get("email")))

    if g.user is None:
        session.clear()
    else:
        db.set_role(g.user["role"])


def require_role(role):
    def check():
        if g.user is None:
            return redirect(url_for("auth.login"))
        if g.user["role"] != role:
            abort(403)

    return check


def sign_in(user_id, email):
    session.clear()
    session.permanent = True
    session["user_id"] = user_id
    session["email"] = email


def read_registration(form):
    data = {
        "full_name": forms.text(form, "full_name", "Имя и фамилия", 100, 2),
        "email": forms.email(form),
        "phone": forms.phone(form),
        "birth_date": forms.birth_date(form),
    }
    password = form.get("password", "")
    if not 8 <= len(password) <= 128:
        raise ValueError("Пароль: от 8 до 128 символов")
    if password != form.get("password2"):
        raise ValueError("Пароли не совпадают")
    data["password_hash"] = generate_password_hash(password)
    return data


def create_client(data):
    with db.get_db().transaction():
        user = db.query_one("""
            INSERT INTO users (email, password_hash)
            VALUES (%(email)s, %(password_hash)s)
            RETURNING user_id
        """, data)
        db.execute("""
            INSERT INTO clients (user_id, full_name, phone, birth_date)
            VALUES (%(user_id)s, %(full_name)s, %(phone)s, %(birth_date)s)
        """, data | user)
    return user["user_id"]


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.user:
        return redirect(url_for("home.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = db.query_one("SELECT user_id, email, password_hash, role FROM users WHERE email = %s", (email,))
        if user and check_password_hash(user["password_hash"], password):
            sign_in(user["user_id"], user["email"])
            return redirect(url_for("dashboard.page" if user["role"] == "admin" else "client.schedule"))
        flash("Неверный email или пароль", "error")
    return render_template("login.html")


@bp.route("/register", methods=["GET", "POST"])
def register():
    if g.user:
        return redirect(url_for("home.index"))

    if request.method == "POST":
        try:
            data = read_registration(request.form)
            sign_in(create_client(data), data["email"])
            flash("Добро пожаловать! Выберите абонемент, чтобы записываться на занятия.", "success")
            return redirect(url_for("client.memberships"))
        except ValueError as error:
            flash(str(error), "error")
        except psycopg.errors.UniqueViolation as error:
            field = "телефон" if "phone" in error.diag.constraint_name else "email"
            flash(f"Этот {field} уже зарегистрирован", "error")
    return render_template("register.html")


@bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))
