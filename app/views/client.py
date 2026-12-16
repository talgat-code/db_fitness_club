import psycopg
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

import db
import forms
from config import LEVELS, PAYMENT_METHODS
from views.auth import require_role

bp = Blueprint("client", __name__)
bp.before_request(require_role("client"))


def get_memberships():
    return db.query(f"""
        SELECT m.*, p.plan_name, p.visit_limit,
            get_visits_left(m.membership_id) AS visits_left,
            {db.MEMBERSHIP_STATE} AS state
        FROM memberships m
        JOIN membership_plans p ON m.plan_id = p.plan_id
        WHERE m.client_id = %s
        ORDER BY m.start_date DESC, m.membership_id DESC
    """, (g.user["client_id"],))


@bp.get("/schedule")
def schedule():
    level = request.args.get("level")
    filters = {
        "client_id": g.user["client_id"],
        "class_type": forms.optional_int(request.args, "class_type"),
        "trainer": forms.optional_int(request.args, "trainer"),
        "level": level if level in LEVELS else None,
    }
    sessions = db.query("""
        SELECT s.session_id, s.class_type_id, s.starts_at, DATE(s.starts_at) AS day, ct.class_name, ct.level,
            ct.duration_min, ct.calories_burned, ct.description,
            t.full_name AS trainer, h.hall_name, h.capacity,
            get_free_places(s.session_id) AS free_places,
            EXISTS (
                SELECT 1 FROM bookings b
                WHERE b.session_id = s.session_id
                AND b.client_id = %(client_id)s
                AND b.status <> 'cancelled'
            ) AS is_mine
        FROM training_sessions s
        JOIN class_types ct ON s.class_type_id = ct.class_type_id
        JOIN trainers t ON s.trainer_id = t.trainer_id
        JOIN halls h ON s.hall_id = h.hall_id
        WHERE s.starts_at > NOW()
        AND (%(class_type)s::int IS NULL OR s.class_type_id = %(class_type)s::int)
        AND (%(trainer)s::int IS NULL OR s.trainer_id = %(trainer)s::int)
        AND (%(level)s::text IS NULL OR ct.level = %(level)s::text)
        ORDER BY s.starts_at, s.session_id
    """, filters)
    return render_template(
        "client/schedule.html",
        sessions=sessions,
        levels=LEVELS,
        class_type=filters["class_type"],
        trainer=filters["trainer"],
        level=filters["level"],
        active=[m for m in get_memberships() if m["state"] == "Действует"],
        class_types=db.query("SELECT class_type_id, class_name FROM class_types ORDER BY class_name"),
        trainers=db.query("SELECT trainer_id, full_name FROM trainers WHERE is_active = TRUE ORDER BY full_name"),
    )


@bp.post("/sessions/<int:session_id>/book")
def book(session_id):
    try:
        db.execute("CALL book_session(%s, %s)", (g.user["client_id"], session_id))
    except psycopg.errors.RaiseException as error:
        flash(error.diag.message_primary, "error")
        return redirect(url_for("client.schedule"))
    except psycopg.errors.UniqueViolation:
        flash("Вы уже записаны на это занятие", "error")
        return redirect(url_for("client.schedule"))
    flash("Вы записаны на занятие", "success")
    return redirect(url_for("client.bookings"))


@bp.post("/sessions/<int:session_id>/cancel")
def cancel(session_id):
    cancelled = db.execute("""
        UPDATE bookings
        SET status = 'cancelled'
        WHERE client_id = %s AND session_id = %s AND status = 'booked'
        AND session_id IN (SELECT session_id FROM training_sessions WHERE starts_at > NOW())
    """, (g.user["client_id"], session_id))
    if cancelled:
        flash("Запись отменена, посещение вернулось на абонемент", "success")
    else:
        flash("Запись не найдена, уже отменена или занятие началось", "error")
    return redirect(url_for("client.bookings"))


@bp.get("/bookings")
def bookings():
    rows = db.query("""
        SELECT s.session_id, s.starts_at, s.starts_at > NOW() AS is_future,
            ct.class_name, t.full_name AS trainer, h.hall_name, p.plan_name, b.status
        FROM bookings b
        JOIN training_sessions s ON b.session_id = s.session_id
        JOIN class_types ct ON s.class_type_id = ct.class_type_id
        JOIN trainers t ON s.trainer_id = t.trainer_id
        JOIN halls h ON s.hall_id = h.hall_id
        JOIN memberships m ON b.membership_id = m.membership_id
        JOIN membership_plans p ON m.plan_id = p.plan_id
        WHERE b.client_id = %s
        ORDER BY s.starts_at DESC
    """, (g.user["client_id"],))
    future = [row for row in rows if row["is_future"] and row["status"] == "booked"]
    past = [row for row in rows if row not in future]
    visits = sum(row["status"] == "attended" for row in rows)
    return render_template("client/bookings.html", future=future[::-1], past=past, visits=visits)


@bp.get("/memberships")
def memberships():
    plans = db.query("SELECT * FROM membership_plans WHERE is_active = TRUE ORDER BY price, plan_id")
    return render_template("client/memberships.html", memberships=get_memberships(), plans=plans)


def buy_membership(plan_id, method):
    try:
        db.execute("CALL buy_membership(%s, %s, %s)", (g.user["client_id"], plan_id, method))
    except psycopg.errors.RaiseException as error:
        flash(error.diag.message_primary, "error")
        return
    if method == "cash":
        flash("Абонемент оформлен. Оплатите его на ресепшен, после этого можно записываться на занятия.", "success")
    else:
        flash("Абонемент оплачен. Теперь можно записаться на занятие.", "success")


@bp.route("/plans/<int:plan_id>/buy", methods=["GET", "POST"])
def buy(plan_id):
    if any(m["state"] in ("Действует", "Ждёт оплаты") for m in get_memberships()):
        flash("У вас уже есть абонемент. Новый можно купить, когда закончится текущий.", "error")
        return redirect(url_for("client.memberships"))

    if request.method == "POST":
        method = request.form.get("method")
        if method in PAYMENT_METHODS:
            buy_membership(plan_id, method)
            return redirect(url_for("client.memberships"))
        flash("Выберите способ оплаты", "error")

    plan = db.query_one("SELECT * FROM membership_plans WHERE plan_id = %s AND is_active = TRUE", (plan_id,))
    if plan is None:
        abort(404)
    return render_template("client/buy.html", plan=plan)


@bp.route("/profile", methods=["GET", "POST"])
def profile():
    client_id = g.user["client_id"]
    if request.method == "POST":
        try:
            data = {
                "client_id": client_id,
                "full_name": forms.text(request.form, "full_name", "Имя и фамилия", 100, 2),
                "phone": forms.phone(request.form),
                "birth_date": forms.birth_date(request.form),
            }
            db.execute("""
                UPDATE clients
                SET full_name = %(full_name)s, phone = %(phone)s, birth_date = %(birth_date)s
                WHERE client_id = %(client_id)s
            """, data)
            flash("Профиль сохранён", "success")
            return redirect(url_for("client.profile"))
        except ValueError as error:
            flash(str(error), "error")
        except psycopg.errors.UniqueViolation:
            flash("Этот телефон уже используется другим клиентом", "error")

    client = db.query_one("SELECT * FROM clients WHERE client_id = %s", (client_id,))
    return render_template("client/profile.html", client=client)
