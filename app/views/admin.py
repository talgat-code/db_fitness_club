import psycopg
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

import db
import forms
from config import STATUS_NAMES
from views.auth import require_role

PAGE_SIZE = 25
MEMBERSHIP_STATES = ("Действует", "Ждёт оплаты", "Посещения закончились", "Закончился", "Отменён")

bp = Blueprint("admin", __name__, url_prefix="/admin")
bp.before_request(require_role("admin"))


def get_class_types():
    return db.query("SELECT class_type_id, class_name FROM class_types ORDER BY class_name")


@bp.get("/sessions")
def sessions():
    class_type = forms.optional_int(request.args, "class_type")
    if request.args.get("period") == "past":
        period, sign, order = "past", "<=", "DESC"
    else:
        period, sign, order = "future", ">", "ASC"

    condition = f"""
        WHERE s.starts_at {sign} NOW()
        AND (%(class_type)s::int IS NULL OR s.class_type_id = %(class_type)s::int)
    """
    params = {"class_type": class_type, "size": PAGE_SIZE}
    total = db.query_one(f"SELECT COUNT(*) AS cnt FROM training_sessions s {condition}", params)["cnt"]
    page, pages = forms.page(request.args, total, PAGE_SIZE)
    params["offset"] = (page - 1) * PAGE_SIZE

    rows = db.query(f"""
        SELECT s.session_id, s.starts_at, ct.class_name, t.full_name AS trainer,
            h.hall_name, h.capacity, COUNT(b.client_id) AS booked
        FROM training_sessions s
        JOIN class_types ct ON s.class_type_id = ct.class_type_id
        JOIN trainers t ON s.trainer_id = t.trainer_id
        JOIN halls h ON s.hall_id = h.hall_id
        LEFT JOIN bookings b ON s.session_id = b.session_id AND b.status <> 'cancelled'
        {condition}
        GROUP BY s.session_id, ct.class_type_id, t.trainer_id, h.hall_id
        ORDER BY s.starts_at {order}, s.session_id
        LIMIT %(size)s OFFSET %(offset)s
    """, params)
    return render_template(
        "admin/sessions.html",
        sessions=rows,
        period=period,
        class_type=class_type,
        class_types=get_class_types(),
        page=page,
        pages=pages,
    )


def render_session_form(data, title):
    trainers = db.query("""
        SELECT trainer_id, full_name
        FROM trainers
        WHERE is_active = TRUE OR trainer_id = %s
        ORDER BY full_name
    """, (data.get("trainer_id"),))
    halls = db.query("""
        SELECT hall_id, hall_name || ', мест: ' || capacity AS hall_name
        FROM halls
        ORDER BY hall_name
    """)
    return render_template(
        "admin/session_form.html",
        training=data,
        title=title,
        class_types=get_class_types(),
        trainers=trainers,
        halls=halls,
    )


def check_booked_session(old, new):
    if new["starts_at"] != old["starts_at"] or new["class_type_id"] != old["class_type_id"]:
        raise ValueError("На занятие уже записаны клиенты: можно сменить только тренера и зал")
    hall = db.query_one("SELECT capacity FROM halls WHERE hall_id = %s", (new["hall_id"],))
    if hall and hall["capacity"] < old["booked"]:
        raise ValueError("Записанные клиенты не поместятся в этот зал")


def read_session(old=None):
    form = request.form
    new = {
        "class_type_id": forms.choice(form, "class_type_id", "Вид занятия"),
        "trainer_id": forms.choice(form, "trainer_id", "Тренер"),
        "hall_id": forms.choice(form, "hall_id", "Зал"),
        "starts_at": forms.date_time(form, "starts_at", "Начало"),
    }
    time_changed = old is None or new["starts_at"] != old["starts_at"]
    now = db.query_one("SELECT LOCALTIMESTAMP AS now")["now"]
    if time_changed and new["starts_at"] <= now:
        raise ValueError("Начало занятия должно быть в будущем")
    if old:
        new["session_id"] = old["session_id"]
        if old["booked"]:
            check_booked_session(old, new)
    return new


def save_session(sql, old=None):
    try:
        return db.query_one(sql, read_session(old))
    except ValueError as error:
        flash(str(error), "error")
    except psycopg.errors.UniqueViolation:
        flash("В это время тренер или зал уже заняты", "error")
    except psycopg.errors.ForeignKeyViolation:
        flash("Выберите значения из списка", "error")
    return None


@bp.route("/sessions/new", methods=["GET", "POST"])
def session_new():
    if request.method == "POST":
        saved = save_session("""
            INSERT INTO training_sessions (class_type_id, trainer_id, hall_id, starts_at)
            VALUES (%(class_type_id)s, %(trainer_id)s, %(hall_id)s, %(starts_at)s)
            RETURNING session_id
        """)
        if saved:
            flash("Занятие добавлено в расписание", "success")
            return redirect(url_for("admin.session_page", session_id=saved["session_id"]))
    return render_session_form({}, "Новое занятие")


@bp.route("/sessions/<int:session_id>/edit", methods=["GET", "POST"])
def session_edit(session_id):
    data = db.query_one("""
        SELECT s.*, (
            SELECT COUNT(*) FROM bookings b
            WHERE b.session_id = s.session_id AND b.status <> 'cancelled'
        ) AS booked
        FROM training_sessions s
        WHERE s.session_id = %s
    """, (session_id,))
    if data is None:
        abort(404)

    if request.method == "POST":
        saved = save_session("""
            UPDATE training_sessions
            SET class_type_id = %(class_type_id)s, trainer_id = %(trainer_id)s,
                hall_id = %(hall_id)s, starts_at = %(starts_at)s
            WHERE session_id = %(session_id)s
            RETURNING session_id
        """, data)
        if saved:
            flash("Изменения сохранены", "success")
            return redirect(url_for("admin.session_page", session_id=session_id))
    return render_session_form(data, f"Занятие №{session_id}")


@bp.get("/sessions/<int:session_id>")
def session_page(session_id):
    data = db.query_one("""
        SELECT s.*, s.starts_at <= NOW() AS is_started, ct.class_name, ct.level,
            ct.duration_min, t.full_name AS trainer, h.hall_name, h.capacity
        FROM training_sessions s
        JOIN class_types ct ON s.class_type_id = ct.class_type_id
        JOIN trainers t ON s.trainer_id = t.trainer_id
        JOIN halls h ON s.hall_id = h.hall_id
        WHERE s.session_id = %s
    """, (session_id,))
    if data is None:
        abort(404)

    people = db.query("""
        SELECT b.client_id, c.full_name, c.phone, p.plan_name, b.booked_at, b.status
        FROM bookings b
        JOIN clients c ON b.client_id = c.client_id
        JOIN memberships m ON b.membership_id = m.membership_id
        JOIN membership_plans p ON m.plan_id = p.plan_id
        WHERE b.session_id = %s
        ORDER BY c.full_name
    """, (session_id,))
    booked = sum(person["status"] != "cancelled" for person in people)
    return render_template("admin/session.html", training=data, people=people, booked=booked)


@bp.post("/sessions/<int:session_id>/delete")
def session_delete(session_id):
    try:
        if not db.execute("DELETE FROM training_sessions WHERE session_id = %s", (session_id,)):
            abort(404)
    except psycopg.errors.ForeignKeyViolation:
        flash("Удалить нельзя: на занятие записывались клиенты.", "error")
        return redirect(url_for("admin.session_page", session_id=session_id))
    flash("Занятие удалено", "success")
    return redirect(url_for("admin.sessions"))


@bp.post("/sessions/<int:session_id>/clients/<int:client_id>")
def booking_status(session_id, client_id):
    status = request.form.get("status")
    if status not in ("attended", "missed", "cancelled"):
        abort(400, "Неизвестный статус")

    # Отменить можно запись на будущее занятие, отметить посещение - на прошедшем
    sign = ">" if status == "cancelled" else "<="
    changed = db.execute(f"""
        UPDATE bookings
        SET status = %s
        WHERE session_id = %s AND client_id = %s AND status <> 'cancelled'
        AND session_id IN (SELECT session_id FROM training_sessions WHERE starts_at {sign} NOW())
    """, (status, session_id, client_id))
    if changed:
        flash("Статус записи изменён", "success")
    else:
        flash("Этот статус сейчас поставить нельзя", "error")
    return redirect(url_for("admin.session_page", session_id=session_id))


@bp.get("/bookings")
def bookings():
    status = request.args.get("status")
    if status not in STATUS_NAMES:
        status = None

    condition = "WHERE %(status)s::text IS NULL OR b.status = %(status)s::text"
    params = {"status": status, "size": PAGE_SIZE}
    total = db.query_one(f"SELECT COUNT(*) AS cnt FROM bookings b {condition}", params)["cnt"]
    page, pages = forms.page(request.args, total, PAGE_SIZE)
    params["offset"] = (page - 1) * PAGE_SIZE

    rows = db.query(f"""
        SELECT b.session_id, b.booked_at, b.status, c.full_name, s.starts_at,
            ct.class_name, t.full_name AS trainer
        FROM bookings b
        JOIN clients c ON b.client_id = c.client_id
        JOIN training_sessions s ON b.session_id = s.session_id
        JOIN class_types ct ON s.class_type_id = ct.class_type_id
        JOIN trainers t ON s.trainer_id = t.trainer_id
        {condition}
        ORDER BY b.booked_at DESC, b.session_id DESC, b.client_id
        LIMIT %(size)s OFFSET %(offset)s
    """, params)
    return render_template("admin/bookings.html", bookings=rows, status=status, page=page, pages=pages)


@bp.get("/memberships")
def memberships():
    state = request.args.get("state")
    if state not in MEMBERSHIP_STATES:
        state = None

    rows = db.query(f"""
        WITH list AS (
            SELECT m.*, c.full_name, p.plan_name, p.visit_limit,
            get_visits_left(m.membership_id) AS visits_left,
            {db.MEMBERSHIP_STATE} AS state
            FROM memberships m
            JOIN clients c ON m.client_id = c.client_id
            JOIN membership_plans p ON m.plan_id = p.plan_id
        )
        SELECT *
        FROM list
        WHERE %(state)s::text IS NULL OR state = %(state)s::text
        ORDER BY start_date DESC, membership_id DESC
    """, {"state": state})
    return render_template("admin/memberships.html", memberships=rows, current_state=state, states=MEMBERSHIP_STATES)


@bp.post("/memberships/<int:membership_id>/pay")
def membership_pay(membership_id):
    changed = db.execute("""
        UPDATE memberships
        SET paid_date = CURRENT_DATE
        WHERE membership_id = %s AND paid_date IS NULL AND status = 'active'
    """, (membership_id,))
    if changed:
        flash("Оплата отмечена, клиент может записываться на занятия", "success")
    else:
        flash("Оплата уже отмечена или абонемент отменён", "error")
    return redirect(url_for("admin.memberships"))


@bp.post("/memberships/<int:membership_id>/cancel")
def membership_cancel(membership_id):
    with db.get_db().transaction():
        changed = db.execute("""
            UPDATE memberships
            SET status = 'cancelled'
            WHERE membership_id = %s AND status = 'active'
        """, (membership_id,))
        db.execute("""
            UPDATE bookings
            SET status = 'cancelled'
            WHERE membership_id = %s AND status = 'booked'
        """, (membership_id,))
    if changed:
        flash("Абонемент отменён, записи на будущие занятия сняты", "success")
    else:
        flash("Абонемент не найден или уже отменён", "error")
    return redirect(url_for("admin.memberships"))


@bp.get("/clients")
def clients():
    search = request.args.get("q", "").strip()[:100]
    rows = db.query("""
        SELECT c.client_id, c.full_name, c.phone, c.birth_date, u.email,
            COALESCE(SUM(m.price), 0) AS total_paid,
            (SELECT COUNT(*) FROM bookings b WHERE b.client_id = c.client_id AND b.status = 'attended') AS visits
        FROM clients c
        JOIN users u ON c.user_id = u.user_id
        LEFT JOIN memberships m ON c.client_id = m.client_id AND m.status = 'active' AND m.paid_date IS NOT NULL
        WHERE c.full_name ILIKE %(search)s OR c.phone ILIKE %(search)s OR u.email ILIKE %(search)s
        GROUP BY c.client_id, u.user_id
        ORDER BY total_paid DESC, c.full_name
    """, {"search": db.like(search)})
    return render_template("admin/clients.html", clients=rows, search=search)


@bp.get("/reports")
def reports():
    return render_template(
        "admin/reports.html",
        monthly_sales=db.query("SELECT * FROM report_monthly_sales"),
        class_popularity=db.query("SELECT * FROM report_class_popularity"),
        client_groups=db.query("SELECT * FROM report_client_groups"),
    )
