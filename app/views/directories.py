import psycopg
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

import db
import forms
from config import LEVELS
from views.auth import require_role

bp = Blueprint("directories", __name__, url_prefix="/admin/directories")
bp.before_request(require_role("admin"))


def read_phone(form, name, _label):
    return forms.phone(form, name)


def read_level(form, name, label):
    if form.get(name) not in LEVELS:
        raise ValueError(f"Выберите значение в поле «{label}»")
    return form[name]


def read_visit_limit(form, name, label):
    if not form.get(name, "").strip():
        return None
    return forms.integer(form, name, label, 1, 1000)


def read_flag(form, name, _label):
    return form.get(name) == "1"


def field(name, label, kind, read, *limits):
    return {"name": name, "label": label, "kind": kind, "read": read, "limits": limits}


DIRECTORIES = {
    "trainers": {
        "title": "Тренеры",
        "singular": "Тренер",
        "key": "trainer_id",
        "name": "full_name",
        "used_in": "training_sessions",
        "fields": [
            field("full_name", "Имя и фамилия", "text", forms.text, 100, 2),
            field("phone", "Телефон", "tel", read_phone),
            field("specialization", "Специализация", "text", forms.text, 100, 2),
            field("is_active", "Работает в клубе", "flag", read_flag),
        ],
    },
    "halls": {
        "title": "Залы",
        "singular": "Зал",
        "key": "hall_id",
        "name": "hall_name",
        "used_in": "training_sessions",
        "fields": [
            field("hall_name", "Название", "text", forms.text, 50, 2),
            field("capacity", "Вместимость, человек", "number", forms.integer, 1, 500),
        ],
    },
    "class_types": {
        "title": "Виды занятий",
        "singular": "Вид занятия",
        "key": "class_type_id",
        "name": "class_name",
        "used_in": "training_sessions",
        "fields": [
            field("class_name", "Название", "text", forms.text, 50, 2),
            field("level", "Уровень", "level", read_level),
            field("duration_min", "Длительность, мин", "number", forms.integer, 15, 180),
            field("calories_burned", "Расход, ккал", "number", forms.integer, 50, 1500),
            field("description", "Описание", "long", forms.optional_text, 1000),
        ],
    },
    "membership_plans": {
        "title": "Тарифы",
        "singular": "Тариф",
        "key": "plan_id",
        "name": "plan_name",
        "used_in": "memberships",
        "fields": [
            field("plan_name", "Название", "text", forms.text, 50, 2),
            field("duration_days", "Срок, дней", "number", forms.integer, 1, 1000),
            field("visit_limit", "Посещений (пусто: без ограничения)", "optional", read_visit_limit),
            field("price", "Цена, ₸", "price", forms.price),
            field("is_active", "В продаже", "flag", read_flag),
        ],
    },
}
DEFAULTS = {"is_active": True, "duration_min": 60, "calories_burned": 300}
TABLE = "<any(trainers, halls, class_types, membership_plans):table>"


def get_row(table, row_id):
    key = DIRECTORIES[table]["key"]
    row = db.query_one(f"SELECT * FROM {table} WHERE {key} = %s", (row_id,))
    if row is None:
        abort(404)
    return row


def insert_row(table, values):
    columns = ", ".join(values)
    placeholders = ", ".join(f"%({name})s" for name in values)
    db.execute(f"INSERT INTO {table} ({columns}) VALUES ({placeholders})", values)


def update_row(table, row_id, values):
    key = DIRECTORIES[table]["key"]
    assignments = ", ".join(f"{name} = %({name})s" for name in values)
    db.execute(f"UPDATE {table} SET {assignments} WHERE {key} = %(row_id)s", values | {"row_id": row_id})


@bp.get("/")
def index():
    return redirect(url_for("directories.show", table="trainers"))


@bp.get(f"/{TABLE}")
def show(table):
    directory = DIRECTORIES[table]
    key = directory["key"]
    rows = db.query(f"""
        SELECT t.*, (SELECT COUNT(*) FROM {directory["used_in"]} u WHERE u.{key} = t.{key}) AS used
        FROM {table} t
        ORDER BY t.{directory["name"]}
    """)
    return render_template(
        "admin/directory.html", directory=directory, table=table, rows=rows, directories=DIRECTORIES
    )


@bp.route(f"/{TABLE}/new", methods=["GET", "POST"])
@bp.route(f"/{TABLE}/<int:row_id>", methods=["GET", "POST"])
def edit(table, row_id=None):
    directory = DIRECTORIES[table]
    row = DEFAULTS if row_id is None else get_row(table, row_id)

    if request.method == "POST":
        try:
            values = {
                item["name"]: item["read"](request.form, item["name"], item["label"], *item["limits"])
                for item in directory["fields"]
            }
            if row_id is None:
                insert_row(table, values)
                flash("Запись добавлена", "success")
            else:
                update_row(table, row_id, values)
                flash("Изменения сохранены", "success")
            return redirect(url_for("directories.show", table=table))
        except ValueError as error:
            flash(str(error), "error")
        except psycopg.errors.UniqueViolation:
            flash("Такой телефон уже есть" if table == "trainers" else "Такое название уже есть", "error")
    return render_template(
        "admin/directory_form.html", directory=directory, table=table, row=row, row_id=row_id, levels=LEVELS
    )


@bp.post(f"/{TABLE}/<int:row_id>/delete")
def delete(table, row_id):
    key = DIRECTORIES[table]["key"]
    try:
        if not db.execute(f"DELETE FROM {table} WHERE {key} = %s", (row_id,)):
            abort(404)
        flash("Запись удалена", "success")
    except psycopg.errors.ForeignKeyViolation:
        if table in ("trainers", "membership_plans"):
            db.execute(f"UPDATE {table} SET is_active = FALSE WHERE {key} = %s", (row_id,))
            flash("Запись используется в истории, поэтому она не удалена, а отключена", "info")
        else:
            flash("Нельзя удалить: запись используется в расписании", "error")
    return redirect(url_for("directories.show", table=table))
