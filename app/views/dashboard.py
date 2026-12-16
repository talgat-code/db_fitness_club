from datetime import date
from textwrap import dedent

import psycopg
from flask import Blueprint, jsonify, render_template, request

import db
import forms
from views.auth import require_role

bp = Blueprint("dashboard", __name__, url_prefix="/admin/dashboard")
bp.before_request(require_role("admin"))

KPI = ("revenue", "memberships_sold", "bookings_count", "visits")
DETAILS = ("months", "classes", "statuses", "trainers")

QUERIES = {
    "revenue": """
        SELECT COALESCE(SUM(m.price), 0) AS value
        FROM memberships m
        WHERE m.status = 'active'
        AND m.paid_date BETWEEN %(date_from)s AND %(date_to)s{plan}
    """,
    "memberships_sold": """
        SELECT COUNT(*) AS value
        FROM memberships m
        WHERE m.status = 'active'
        AND m.paid_date BETWEEN %(date_from)s AND %(date_to)s{plan}
    """,
    "bookings_count": """
        SELECT COUNT(*) AS value
        FROM bookings b
        JOIN training_sessions s ON b.session_id = s.session_id
        JOIN memberships m ON b.membership_id = m.membership_id
        WHERE b.status <> 'cancelled'
        AND DATE(s.starts_at) BETWEEN %(date_from)s AND %(date_to)s{plan}
    """,
    "visits": """
        SELECT COUNT(*) AS value
        FROM bookings b
        JOIN training_sessions s ON b.session_id = s.session_id
        JOIN memberships m ON b.membership_id = m.membership_id
        WHERE b.status = 'attended'
        AND DATE(s.starts_at) BETWEEN %(date_from)s AND %(date_to)s{plan}
    """,
    "months": """
        SELECT TO_CHAR(m.paid_date, 'YYYY-MM') AS label, SUM(m.price) AS value
        FROM memberships m
        WHERE m.status = 'active'
        AND m.paid_date BETWEEN %(date_from)s AND %(date_to)s{plan}
        GROUP BY TO_CHAR(m.paid_date, 'YYYY-MM')
        ORDER BY label
    """,
    "classes": """
        SELECT ct.class_name AS label, COUNT(*) AS value
        FROM bookings b
        JOIN training_sessions s ON b.session_id = s.session_id
        JOIN class_types ct ON s.class_type_id = ct.class_type_id
        JOIN memberships m ON b.membership_id = m.membership_id
        WHERE b.status <> 'cancelled'
        AND DATE(s.starts_at) BETWEEN %(date_from)s AND %(date_to)s{plan}
        GROUP BY ct.class_name
        ORDER BY value DESC, label
    """,
    "statuses": """
        SELECT b.status AS label, COUNT(*) AS value
        FROM bookings b
        JOIN training_sessions s ON b.session_id = s.session_id
        JOIN memberships m ON b.membership_id = m.membership_id
        WHERE DATE(s.starts_at) BETWEEN %(date_from)s AND %(date_to)s{plan}
        GROUP BY b.status
        ORDER BY value DESC, label
    """,
    "trainers": """
        SELECT t.full_name,
        COUNT(DISTINCT s.session_id) AS sessions_count,
        COUNT(DISTINCT b.client_id) AS clients_count,
        COUNT(*) AS bookings_count,
        SUM(CASE WHEN b.status = 'attended' THEN 1 ELSE 0 END) AS visits,
        SUM(CASE WHEN b.status = 'missed' THEN 1 ELSE 0 END) AS missed
        FROM bookings b
        JOIN training_sessions s ON b.session_id = s.session_id
        JOIN trainers t ON s.trainer_id = t.trainer_id
        JOIN memberships m ON b.membership_id = m.membership_id
        WHERE b.status <> 'cancelled'
        AND DATE(s.starts_at) BETWEEN %(date_from)s AND %(date_to)s{plan}
        GROUP BY t.trainer_id, t.full_name
        ORDER BY bookings_count DESC, t.full_name
    """,
}


@bp.get("/")
def page():
    plans = db.query("SELECT plan_id, plan_name FROM membership_plans ORDER BY plan_name")
    return render_template("admin/dashboard.html", plans=plans)


def read_filters():
    try:
        date_from = date.fromisoformat(request.args.get("from", "").strip() or "2020-01-01")
        date_to = date.fromisoformat(request.args.get("to", "").strip() or "2099-12-31")
    except ValueError:
        raise ValueError("Введите корректную дату.") from None
    if date_from > date_to:
        raise ValueError("Дата начала позже даты окончания.")
    return {"date_from": date_from, "date_to": date_to, "plan": forms.optional_int(request.args, "plan")}


@bp.get("/data")
def data():
    try:
        params = read_filters()
    except ValueError as error:
        return jsonify(error=str(error)), 400

    plan_filter = "\nAND m.plan_id = %(plan)s" if params["plan"] else ""
    cursor = psycopg.ClientCursor(db.get_db())
    rows, sql = {}, {}
    for name, template in QUERIES.items():
        query = dedent(template).strip().replace("{plan}", plan_filter)
        rows[name] = db.query(query, params)
        sql[name] = cursor.mogrify(query, params) + ";"

    for row in rows["revenue"] + rows["months"]:
        row["value"] = float(row["value"])

    result = {name: rows[name] for name in DETAILS}
    result["kpi"] = {name: rows[name][0]["value"] for name in KPI}
    result["sql"] = {name: sql[name] for name in DETAILS}
    result["sql"]["kpi"] = "\n\n".join(sql[name] for name in KPI)
    result["updated"] = db.query_one("SELECT TO_CHAR(NOW(), 'HH24:MI:SS') AS time")["time"]

    response = jsonify(result)
    response.headers["Cache-Control"] = "no-store"
    return response
