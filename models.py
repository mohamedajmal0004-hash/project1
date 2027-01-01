import json
import os
import sqlite3
from datetime import date, datetime
from flask import current_app, g


def get_db():
    if "db" not in g:
        db_path = current_app.config["DATABASE"]
        if db_path != ":memory:":
            os.makedirs(os.path.dirname(db_path), exist_ok=True)
        conn = sqlite3.connect(db_path, detect_types=sqlite3.PARSE_DECLTYPES)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        g.db = conn
    return g.db


def close_db(e=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    schema_path = os.path.join(current_app.root_path, "schema.sql")
    with open(schema_path, "r", encoding="utf-8") as f:
        db.executescript(f.read())
    db.commit()


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

def create_user(full_name: str, email: str, password_hash: str) -> int:
    db = get_db()
    cur = db.execute(
        "INSERT INTO users (full_name, email, password_hash) VALUES (?, ?, ?)",
        (full_name.strip(), email.strip().lower(), password_hash),
    )
    db.commit()
    return cur.lastrowid


def get_user_by_email(email: str):
    return get_db().execute(
        "SELECT * FROM users WHERE email = ?", (email.strip().lower(),)
    ).fetchone()


def get_user_by_id(user_id: int):
    return get_db().execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def update_user_name(user_id: int, full_name: str):
    db = get_db()
    db.execute(
        "UPDATE users SET full_name = ?, updated_at = datetime('now') WHERE id = ?",
        (full_name.strip(), user_id),
    )
    db.commit()


def update_user_password(user_id: int, password_hash: str):
    db = get_db()
    db.execute(
        "UPDATE users SET password_hash = ?, updated_at = datetime('now') WHERE id = ?",
        (password_hash, user_id),
    )
    db.commit()


def delete_user_account(user_id: int):
    db = get_db()
    db.execute("DELETE FROM users WHERE id = ?", (user_id,))
    db.commit()


# ---------------------------------------------------------------------------
# Profiles
# ---------------------------------------------------------------------------

def get_profile(user_id: int):
    return get_db().execute(
        "SELECT * FROM profiles WHERE user_id = ?", (user_id,)
    ).fetchone()


def upsert_profile(user_id: int, data: dict):
    db = get_db()
    existing = get_profile(user_id)
    if existing:
        db.execute(
            """
            UPDATE profiles
            SET age = ?, gender = ?, height_cm = ?, current_weight_kg = ?,
                target_weight_kg = ?, fitness_goal = ?, start_date = ?,
                target_date = ?, activity_level = ?, gym_availability = ?,
                food_preference = ?, updated_at = datetime('now')
            WHERE user_id = ?
            """,
            (
                int(data["age"]),
                data["gender"],
                float(data["height_cm"]),
                float(data["current_weight_kg"]),
                float(data["target_weight_kg"]),
                data["fitness_goal"],
                data["start_date"],
                data["target_date"],
                data["activity_level"],
                1 if data["gym_availability"] else 0,
                data["food_preference"],
                user_id,
            ),
        )
    else:
        starting_w = float(data.get("starting_weight_kg", data["current_weight_kg"]))
        db.execute(
            """
            INSERT INTO profiles (
                user_id, age, gender, height_cm, starting_weight_kg,
                current_weight_kg, target_weight_kg, fitness_goal,
                start_date, target_date, activity_level, gym_availability,
                food_preference
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                int(data["age"]),
                data["gender"],
                float(data["height_cm"]),
                starting_w,
                float(data["current_weight_kg"]),
                float(data["target_weight_kg"]),
                data["fitness_goal"],
                data["start_date"],
                data["target_date"],
                data["activity_level"],
                1 if data["gym_availability"] else 0,
                data["food_preference"],
            ),
        )
    db.commit()


def sync_profile_current_weight(user_id: int):
    """Keep profile.current_weight_kg synced with the latest weight entry."""
    db = get_db()
    latest = db.execute(
        """
        SELECT weight_kg FROM weight_entries
        WHERE user_id = ?
        ORDER BY entry_date DESC
        LIMIT 1
        """,
        (user_id,),
    ).fetchone()
    if latest:
        db.execute(
            "UPDATE profiles SET current_weight_kg = ?, updated_at = datetime('now') WHERE user_id = ?",
            (latest["weight_kg"], user_id),
        )
        db.commit()


def compute_profile_metrics(profile) -> dict:
    """Auto-calculate transformation metrics from a user profile."""
    if not profile:
        return {}
    start_w = float(profile["starting_weight_kg"])
    current_w = float(profile["current_weight_kg"])
    target_w = float(profile["target_weight_kg"])
    start_dt = date.fromisoformat(profile["start_date"])
    target_dt = date.fromisoformat(profile["target_date"])
    today = date.today()

    total_days = max(1, (target_dt - start_dt).days)
    days_elapsed = max(0, (today - start_dt).days)
    days_completed = min(days_elapsed, total_days)
    days_remaining = max(0, (target_dt - today).days)

    total_diff = round(target_w - start_w, 2)  # negative for loss, positive for gain
    changed = round(current_w - start_w, 2)
    remaining = round(target_w - current_w, 2)

    weeks_total = max(1.0, total_days / 7.0)
    required_weekly_change = round(total_diff / weeks_total, 2)

    # Progress % toward target weight
    if abs(total_diff) < 0.05:
        # Maintenance / General Fitness without big weight delta: use timeline progress
        progress_pct = round(min(100.0, max(0.0, (days_completed / total_days) * 100.0)), 1)
    elif total_diff < 0:
        # Weight loss / fat loss goal
        achieved = start_w - current_w
        progress_pct = round(min(100.0, max(0.0, (achieved / abs(total_diff)) * 100.0)), 1)
    else:
        # Weight gain / muscle building goal
        achieved = current_w - start_w
        progress_pct = round(min(100.0, max(0.0, (achieved / total_diff) * 100.0)), 1)

    height_m = float(profile["height_cm"]) / 100.0
    bmi = round(current_w / (height_m * height_m), 1) if height_m > 0 else 0.0
    if bmi < 18.5:
        bmi_category = "Underweight"
    elif bmi < 25.0:
        bmi_category = "Normal"
    elif bmi < 30.0:
        bmi_category = "Overweight"
    else:
        bmi_category = "Obese"

    return {
        "starting_weight_kg": start_w,
        "current_weight_kg": current_w,
        "target_weight_kg": target_w,
        "total_weight_diff": total_diff,
        "total_weight_diff_abs": round(abs(total_diff), 2),
        "weight_changed": changed,
        "weight_remaining": remaining,
        "weight_remaining_abs": round(abs(remaining), 2),
        "total_days": total_days,
        "days_completed": days_completed,
        "days_remaining": days_remaining,
        "time_progress_pct": round(min(100.0, max(0.0, (days_completed / total_days) * 100.0)), 1),
        "required_weekly_change": required_weekly_change,
        "progress_pct": progress_pct,
        "bmi": bmi,
        "bmi_category": bmi_category,
        "is_loss_goal": total_diff < -0.05,
        "is_gain_goal": total_diff > 0.05,
    }


# ---------------------------------------------------------------------------
# Checklist items & daily progress
# ---------------------------------------------------------------------------

def get_checklist_items(user_id: int, include_inactive: bool = False):
    sql = "SELECT * FROM checklist_items WHERE user_id = ?"
    params = [user_id]
    if not include_inactive:
        sql += " AND is_active = 1"
    sql += " ORDER BY sort_order ASC, id ASC"
    return get_db().execute(sql, params).fetchall()


def seed_checklist_items(user_id: int, items: list[dict], replace_defaults: bool = False):
    db = get_db()
    if replace_defaults:
        db.execute(
            "UPDATE checklist_items SET is_active = 0 WHERE user_id = ? AND is_custom = 0",
            (user_id,),
        )
    for idx, item in enumerate(items):
        db.execute(
            """
            INSERT INTO checklist_items (user_id, category, title, description, is_custom, is_active, sort_order)
            VALUES (?, ?, ?, ?, 0, 1, ?)
            """,
            (user_id, item["category"], item["title"], item.get("description", ""), idx + 1),
        )
    db.commit()


def add_checklist_item(user_id: int, category: str, title: str, description: str = "", is_custom: int = 1) -> int:
    db = get_db()
    max_order = db.execute(
        "SELECT COALESCE(MAX(sort_order), 0) AS m FROM checklist_items WHERE user_id = ?",
        (user_id,),
    ).fetchone()["m"]
    cur = db.execute(
        """
        INSERT INTO checklist_items (user_id, category, title, description, is_custom, is_active, sort_order)
        VALUES (?, ?, ?, ?, ?, 1, ?)
        """,
        (user_id, category, title.strip(), description.strip(), is_custom, max_order + 1),
    )
    db.commit()
    return cur.lastrowid


def get_checklist_item(user_id: int, item_id: int):
    return get_db().execute(
        "SELECT * FROM checklist_items WHERE id = ? AND user_id = ?",
        (item_id, user_id),
    ).fetchone()


def update_checklist_item(user_id: int, item_id: int, category: str, title: str, description: str = "") -> bool:
    db = get_db()
    cur = db.execute(
        """
        UPDATE checklist_items
        SET category = ?, title = ?, description = ?
        WHERE id = ? AND user_id = ?
        """,
        (category, title.strip(), description.strip(), item_id, user_id),
    )
    db.commit()
    return cur.rowcount > 0


def delete_checklist_item(user_id: int, item_id: int) -> bool:
    db = get_db()
    # Soft delete so historical completion logs remain accurate
    cur = db.execute(
        "UPDATE checklist_items SET is_active = 0 WHERE id = ? AND user_id = ?",
        (item_id, user_id),
    )
    db.commit()
    return cur.rowcount > 0


def get_daily_checklist(user_id: int, log_date: str) -> dict:
    db = get_db()
    items = get_checklist_items(user_id, include_inactive=False)
    statuses = db.execute(
        "SELECT item_id, completed FROM daily_task_status WHERE user_id = ? AND log_date = ?",
        (user_id, log_date),
    ).fetchall()
    status_map = {r["item_id"]: bool(r["completed"]) for r in statuses}

    log_row = db.execute(
        "SELECT * FROM daily_logs WHERE user_id = ? AND log_date = ?",
        (user_id, log_date),
    ).fetchone()

    categories_order = ["Morning Routine", "Fitness Routine", "Nutrition", "Lifestyle"]
    grouped = {c: [] for c in categories_order}
    tasks = []
    completed_count = 0

    for item in items:
        done = status_map.get(item["id"], False)
        if done:
            completed_count += 1
        entry = {
            "id": item["id"],
            "category": item["category"],
            "title": item["title"],
            "description": item["description"] or "",
            "is_custom": bool(item["is_custom"]),
            "completed": done,
        }
        tasks.append(entry)
        grouped.setdefault(item["category"], []).append(entry)

    total_count = len(tasks)
    completion_pct = round((completed_count / total_count) * 100.0, 1) if total_count > 0 else 0.0

    # If the log exists and active items changed slightly, reflect current live counts
    return {
        "log_date": log_date,
        "has_entry": log_row is not None or len(statuses) > 0,
        "notes": log_row["notes"] if log_row else "",
        "saved_at": log_row["saved_at"] if log_row else None,
        "total_tasks": total_count,
        "completed_tasks": completed_count,
        "missed_tasks": max(0, total_count - completed_count),
        "completion_pct": completion_pct,
        "tasks": tasks,
        "grouped": grouped,
        "categories": categories_order,
    }


def set_task_status(user_id: int, item_id: int, log_date: str, completed: bool) -> dict:
    db = get_db()
    # Verify ownership
    item = get_checklist_item(user_id, item_id)
    if not item:
        raise ValueError("Checklist item not found.")

    db.execute(
        """
        INSERT INTO daily_task_status (user_id, item_id, log_date, completed, updated_at)
        VALUES (?, ?, ?, ?, datetime('now'))
        ON CONFLICT(user_id, item_id, log_date)
        DO UPDATE SET completed = excluded.completed, updated_at = datetime('now')
        """,
        (user_id, item_id, log_date, 1 if completed else 0),
    )
    db.commit()
    return recalculate_daily_log(user_id, log_date)


def save_daily_log(user_id: int, log_date: str, notes: str = None, completed_ids: list[int] = None) -> dict:
    db = get_db()
    items = get_checklist_items(user_id, include_inactive=False)
    valid_ids = {r["id"] for r in items}

    if completed_ids is not None:
        done_set = {int(i) for i in completed_ids if int(i) in valid_ids}
        for item in items:
            db.execute(
                """
                INSERT INTO daily_task_status (user_id, item_id, log_date, completed, updated_at)
                VALUES (?, ?, ?, ?, datetime('now'))
                ON CONFLICT(user_id, item_id, log_date)
                DO UPDATE SET completed = excluded.completed, updated_at = datetime('now')
                """,
                (user_id, item["id"], log_date, 1 if item["id"] in done_set else 0),
            )
    db.commit()
    return recalculate_daily_log(user_id, log_date, notes=notes)


def recalculate_daily_log(user_id: int, log_date: str, notes: str = None) -> dict:
    db = get_db()
    items = get_checklist_items(user_id, include_inactive=False)
    total = len(items)
    if total > 0:
        item_ids = [r["id"] for r in items]
        placeholders = ",".join("?" for _ in item_ids)
        completed = db.execute(
            f"""
            SELECT COUNT(*) AS c FROM daily_task_status
            WHERE user_id = ? AND log_date = ? AND completed = 1
              AND item_id IN ({placeholders})
            """,
            [user_id, log_date, *item_ids],
        ).fetchone()["c"]
    else:
        completed = 0

    pct = round((completed / total) * 100.0, 1) if total > 0 else 0.0

    existing = db.execute(
        "SELECT id, notes FROM daily_logs WHERE user_id = ? AND log_date = ?",
        (user_id, log_date),
    ).fetchone()

    final_notes = notes if notes is not None else (existing["notes"] if existing else "")

    db.execute(
        """
        INSERT INTO daily_logs (user_id, log_date, notes, total_tasks, completed_tasks, completion_pct, saved_at)
        VALUES (?, ?, ?, ?, ?, ?, datetime('now'))
        ON CONFLICT(user_id, log_date)
        DO UPDATE SET notes = excluded.notes,
                      total_tasks = excluded.total_tasks,
                      completed_tasks = excluded.completed_tasks,
                      completion_pct = excluded.completion_pct,
                      saved_at = datetime('now')
        """,
        (user_id, log_date, final_notes.strip(), total, completed, pct),
    )
    db.commit()
    return {
        "log_date": log_date,
        "total_tasks": total,
        "completed_tasks": completed,
        "missed_tasks": max(0, total - completed),
        "completion_pct": pct,
        "notes": final_notes.strip(),
    }


def get_daily_logs(user_id: int, start_date: str = None, end_date: str = None):
    sql = "SELECT * FROM daily_logs WHERE user_id = ?"
    params = [user_id]
    if start_date:
        sql += " AND log_date >= ?"
        params.append(start_date)
    if end_date:
        sql += " AND log_date <= ?"
        params.append(end_date)
    sql += " ORDER BY log_date ASC"
    return get_db().execute(sql, params).fetchall()


# ---------------------------------------------------------------------------
# Weight entries
# ---------------------------------------------------------------------------

def upsert_weight_entry(user_id: int, entry_date: str, weight_kg: float, note: str = "") -> tuple[int, bool]:
    """Insert or update a weight entry for a given date. Returns (entry_id, created_bool)."""
    db = get_db()
    existing = db.execute(
        "SELECT id FROM weight_entries WHERE user_id = ? AND entry_date = ?",
        (user_id, entry_date),
    ).fetchone()
    if existing:
        db.execute(
            """
            UPDATE weight_entries
            SET weight_kg = ?, note = ?, updated_at = datetime('now')
            WHERE id = ? AND user_id = ?
            """,
            (round(float(weight_kg), 2), note.strip(), existing["id"], user_id),
        )
        db.commit()
        sync_profile_current_weight(user_id)
        return existing["id"], False
    cur = db.execute(
        """
        INSERT INTO weight_entries (user_id, entry_date, weight_kg, note)
        VALUES (?, ?, ?, ?)
        """,
        (user_id, entry_date, round(float(weight_kg), 2), note.strip()),
    )
    db.commit()
    sync_profile_current_weight(user_id)
    return cur.lastrowid, True


def get_weight_entries(user_id: int, start_date: str = None, end_date: str = None, order: str = "ASC"):
    direction = "DESC" if order.upper() == "DESC" else "ASC"
    sql = "SELECT * FROM weight_entries WHERE user_id = ?"
    params = [user_id]
    if start_date:
        sql += " AND entry_date >= ?"
        params.append(start_date)
    if end_date:
        sql += " AND entry_date <= ?"
        params.append(end_date)
    sql += f" ORDER BY entry_date {direction}"
    return get_db().execute(sql, params).fetchall()


def get_weight_entry_by_date(user_id: int, entry_date: str):
    return get_db().execute(
        "SELECT * FROM weight_entries WHERE user_id = ? AND entry_date = ?",
        (user_id, entry_date),
    ).fetchone()


def delete_weight_entry(user_id: int, entry_id: int) -> bool:
    db = get_db()
    cur = db.execute(
        "DELETE FROM weight_entries WHERE id = ? AND user_id = ?",
        (entry_id, user_id),
    )
    db.commit()
    if cur.rowcount > 0:
        sync_profile_current_weight(user_id)
        return True
    return False


# ---------------------------------------------------------------------------
# AI Plans
# ---------------------------------------------------------------------------

def save_ai_plan(user_id: int, plan: dict):
    db = get_db()
    db.execute(
        """
        INSERT INTO ai_plans (
            user_id, daily_calories, protein_g, carbs_g, fat_g,
            water_liters, steps_target, cardio_minutes_week, bmr, tdee,
            safe_weekly_change_kg, safety_note, plan_json, generated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, datetime('now'))
        ON CONFLICT(user_id)
        DO UPDATE SET daily_calories = excluded.daily_calories,
                      protein_g = excluded.protein_g,
                      carbs_g = excluded.carbs_g,
                      fat_g = excluded.fat_g,
                      water_liters = excluded.water_liters,
                      steps_target = excluded.steps_target,
                      cardio_minutes_week = excluded.cardio_minutes_week,
                      bmr = excluded.bmr,
                      tdee = excluded.tdee,
                      safe_weekly_change_kg = excluded.safe_weekly_change_kg,
                      safety_note = excluded.safety_note,
                      plan_json = excluded.plan_json,
                      generated_at = datetime('now')
        """,
        (
            user_id,
            plan["daily_calories"],
            plan["protein_g"],
            plan["carbs_g"],
            plan["fat_g"],
            plan["water_liters"],
            plan["steps_target"],
            plan["cardio_minutes_week"],
            plan["bmr"],
            plan["tdee"],
            plan["safe_weekly_change_kg"],
            plan.get("safety_note", ""),
            json.dumps(plan),
        ),
    )
    db.commit()


def get_ai_plan(user_id: int) -> dict | None:
    row = get_db().execute(
        "SELECT * FROM ai_plans WHERE user_id = ?", (user_id,)
    ).fetchone()
    if not row:
        return None
    payload = json.loads(row["plan_json"])
    payload["generated_at"] = row["generated_at"]
    return payload


# ---------------------------------------------------------------------------
# Reminders
# ---------------------------------------------------------------------------

def get_reminder_settings(user_id: int):
    db = get_db()
    row = db.execute(
        "SELECT * FROM reminder_settings WHERE user_id = ?", (user_id,)
    ).fetchone()
    if not row:
        db.execute("INSERT OR IGNORE INTO reminder_settings (user_id) VALUES (?)", (user_id,))
        db.commit()
        row = db.execute(
            "SELECT * FROM reminder_settings WHERE user_id = ?", (user_id,)
        ).fetchone()
    return row


def update_reminder_settings(user_id: int, data: dict):
    db = get_db()
    get_reminder_settings(user_id)  # Ensure row exists
    db.execute(
        """
        UPDATE reminder_settings
        SET morning_enabled = ?, morning_time = ?,
            workout_enabled = ?, workout_time = ?,
            water_enabled = ?, water_interval_hours = ?,
            checklist_enabled = ?, checklist_time = ?,
            weight_enabled = ?, weight_time = ?,
            sleep_enabled = ?, sleep_time = ?,
            browser_notifications = ?, updated_at = datetime('now')
        WHERE user_id = ?
        """,
        (
            1 if data.get("morning_enabled") else 0,
            data.get("morning_time", "06:30"),
            1 if data.get("workout_enabled") else 0,
            data.get("workout_time", "17:30"),
            1 if data.get("water_enabled") else 0,
            max(1, min(6, int(data.get("water_interval_hours", 2)))),
            1 if data.get("checklist_enabled") else 0,
            data.get("checklist_time", "20:30"),
            1 if data.get("weight_enabled") else 0,
            data.get("weight_time", "07:00"),
            1 if data.get("sleep_enabled") else 0,
            data.get("sleep_time", "22:30"),
            1 if data.get("browser_notifications") else 0,
            user_id,
        ),
    )
    db.commit()


# ---------------------------------------------------------------------------
# Weekly reports cache
# ---------------------------------------------------------------------------

def save_weekly_report(user_id: int, week_start: str, week_end: str, report: dict):
    db = get_db()
    db.execute(
        """
        INSERT INTO weekly_reports (user_id, week_start, week_end, report_json, generated_at)
        VALUES (?, ?, ?, ?, datetime('now'))
        ON CONFLICT(user_id, week_start)
        DO UPDATE SET week_end = excluded.week_end,
                      report_json = excluded.report_json,
                      generated_at = datetime('now')
        """,
        (user_id, week_start, week_end, json.dumps(report)),
    )
    db.commit()


def export_user_data(user_id: int) -> dict:
    user = get_user_by_id(user_id)
    profile = get_profile(user_id)
    return {
        "exported_at": datetime.now().isoformat(),
        "user": {
            "full_name": user["full_name"],
            "email": user["email"],
            "created_at": user["created_at"],
        } if user else None,
        "profile": dict(profile) if profile else None,
        "checklist_items": [dict(r) for r in get_checklist_items(user_id, include_inactive=True)],
        "daily_logs": [dict(r) for r in get_daily_logs(user_id)],
        "weight_entries": [dict(r) for r in get_weight_entries(user_id)],
        "ai_plan": get_ai_plan(user_id),
        "reminders": dict(get_reminder_settings(user_id)),
    }
