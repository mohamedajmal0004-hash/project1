PRAGMA foreign_keys = ON;

-- Users & authentication
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- User fitness profile & transformation parameters
CREATE TABLE IF NOT EXISTS profiles (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    age INTEGER NOT NULL CHECK (age BETWEEN 13 AND 100),
    gender TEXT NOT NULL CHECK (gender IN ('Male', 'Female', 'Other')),
    height_cm REAL NOT NULL CHECK (height_cm BETWEEN 100 AND 250),
    starting_weight_kg REAL NOT NULL CHECK (starting_weight_kg BETWEEN 25 AND 300),
    current_weight_kg REAL NOT NULL CHECK (current_weight_kg BETWEEN 25 AND 300),
    target_weight_kg REAL NOT NULL CHECK (target_weight_kg BETWEEN 25 AND 300),
    fitness_goal TEXT NOT NULL CHECK (fitness_goal IN (
        'Weight Loss',
        'Weight Gain',
        'Muscle Building',
        'Fat Loss',
        'General Fitness',
        'Maintenance'
    )),
    start_date TEXT NOT NULL,
    target_date TEXT NOT NULL,
    activity_level TEXT NOT NULL CHECK (activity_level IN (
        'Sedentary',
        'Lightly Active',
        'Moderately Active',
        'Very Active'
    )),
    gym_availability INTEGER NOT NULL DEFAULT 1 CHECK (gym_availability IN (0, 1)),
    food_preference TEXT NOT NULL CHECK (food_preference IN ('Vegetarian', 'Non-Vegetarian')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

-- Checklist item templates per user (defaults seeded from goal + user custom items)
CREATE TABLE IF NOT EXISTS checklist_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('Morning Routine', 'Fitness Routine', 'Nutrition', 'Lifestyle')),
    title TEXT NOT NULL,
    description TEXT DEFAULT '',
    is_custom INTEGER NOT NULL DEFAULT 0 CHECK (is_custom IN (0, 1)),
    is_active INTEGER NOT NULL DEFAULT 1 CHECK (is_active IN (0, 1)),
    sort_order INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_checklist_items_user ON checklist_items (user_id, is_active, category);

-- Daily summary log (one row per user per date; prevents duplicate daily logs)
CREATE TABLE IF NOT EXISTS daily_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    log_date TEXT NOT NULL,
    notes TEXT DEFAULT '',
    total_tasks INTEGER NOT NULL DEFAULT 0,
    completed_tasks INTEGER NOT NULL DEFAULT 0,
    completion_pct REAL NOT NULL DEFAULT 0.0,
    saved_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (user_id, log_date),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_daily_logs_user_date ON daily_logs (user_id, log_date);

-- Per-task completion record for each date (persists completed / not completed state)
CREATE TABLE IF NOT EXISTS daily_task_status (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    item_id INTEGER NOT NULL,
    log_date TEXT NOT NULL,
    completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1)),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (user_id, item_id, log_date),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (item_id) REFERENCES checklist_items (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_daily_task_status_user_date ON daily_task_status (user_id, log_date);

-- Daily weight tracking entries (one entry per user per date)
CREATE TABLE IF NOT EXISTS weight_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    entry_date TEXT NOT NULL,
    weight_kg REAL NOT NULL CHECK (weight_kg BETWEEN 25 AND 300),
    note TEXT DEFAULT '',
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (user_id, entry_date),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_weight_entries_user_date ON weight_entries (user_id, entry_date);

-- Generated AI fitness plans (JSON payload for workout, nutrition, targets, recovery)
CREATE TABLE IF NOT EXISTS ai_plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    daily_calories INTEGER NOT NULL,
    protein_g INTEGER NOT NULL,
    carbs_g INTEGER NOT NULL,
    fat_g INTEGER NOT NULL,
    water_liters REAL NOT NULL,
    steps_target INTEGER NOT NULL,
    cardio_minutes_week INTEGER NOT NULL,
    bmr INTEGER NOT NULL,
    tdee INTEGER NOT NULL,
    safe_weekly_change_kg REAL NOT NULL,
    safety_note TEXT DEFAULT '',
    plan_json TEXT NOT NULL,
    generated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

-- Saved/cached weekly transformation reports (auto-recomputed when viewed or generated)
CREATE TABLE IF NOT EXISTS weekly_reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    week_start TEXT NOT NULL,
    week_end TEXT NOT NULL,
    report_json TEXT NOT NULL,
    generated_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (user_id, week_start),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);

-- Reminder and notification preferences
CREATE TABLE IF NOT EXISTS reminder_settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL UNIQUE,
    morning_enabled INTEGER NOT NULL DEFAULT 1,
    morning_time TEXT NOT NULL DEFAULT '06:30',
    workout_enabled INTEGER NOT NULL DEFAULT 1,
    workout_time TEXT NOT NULL DEFAULT '17:30',
    water_enabled INTEGER NOT NULL DEFAULT 1,
    water_interval_hours INTEGER NOT NULL DEFAULT 2,
    checklist_enabled INTEGER NOT NULL DEFAULT 1,
    checklist_time TEXT NOT NULL DEFAULT '20:30',
    weight_enabled INTEGER NOT NULL DEFAULT 1,
    weight_time TEXT NOT NULL DEFAULT '07:00',
    sleep_enabled INTEGER NOT NULL DEFAULT 1,
    sleep_time TEXT NOT NULL DEFAULT '22:30',
    browser_notifications INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
);
