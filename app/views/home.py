from flask import Blueprint, g, redirect, render_template, url_for

import db

bp = Blueprint("home", __name__)


@bp.get("/")
def index():
    if g.user and g.user["role"] == "admin":
        return redirect(url_for("dashboard.page"))

    classes = db.query("""
        SELECT class_type_id, class_name, level, duration_min
        FROM class_types
        ORDER BY class_type_id
    """)
    trainers = db.query("""
        SELECT trainer_id, full_name, specialization
        FROM trainers
        WHERE is_active = TRUE
        ORDER BY trainer_id
    """)
    plans = db.query("SELECT * FROM membership_plans WHERE is_active = TRUE ORDER BY price, plan_id")
    sessions = db.query("""
        SELECT s.class_type_id, s.starts_at, ct.class_name, t.full_name AS trainer, h.hall_name
        FROM training_sessions s
        JOIN class_types ct ON s.class_type_id = ct.class_type_id
        JOIN trainers t ON s.trainer_id = t.trainer_id
        JOIN halls h ON s.hall_id = h.hall_id
        WHERE s.starts_at > NOW()
        ORDER BY s.starts_at
        LIMIT 5
    """)
    return render_template("home.html", classes=classes, trainers=trainers, plans=plans, sessions=sessions)
