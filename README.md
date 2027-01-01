# FITTRACK AI — Personal Body Transformation Tracker

A modern, full-stack, obsidian-and-crimson fitness transformation web application built with **Flask**, **SQLite**, **Chart.js**, and responsive CSS/JS.

FITTRACK AI goes beyond tracking scale weight — it measures **daily routine discipline, streaks, and consistency** across Morning Routine, Fitness Routine, Nutrition, and Lifestyle pillars.

## Features

- **Secure Auth & User Isolation**: Werkzeug `scrypt` password hashing, `HttpOnly` sessions, CSRF protection on forms & AJAX APIs, and strict per-user database isolation.
- **Transformation Profile Setup**: Supports Weight Loss, Fat Loss, Muscle Building, Weight Gain, General Fitness, and Maintenance — auto-calculating weight difference, duration, days remaining, BMI, and required weekly pace.
- **AI Fitness Plan Generator**: Evidence-based Mifflin-St Jeor BMR/TDEE calculation, safe calorie floors & weekly rate caps, macro splits, gym/home adaptive workout schedules, and Vegetarian/Non-Vegetarian meal recommendations.
- **Daily Routine & Checklist**: Instant AJAX toggle persistence, live completion percentage & SVG progress ring, custom item add/edit/delete, category filters, and daily notes.
- **Daily Weight Tracking**: One entry per date (updates prevent duplicates), weekly averages, and interactive Chart.js graphs with Daily / Weekly / Monthly views and 7D / 30D / 90D / All filters.
- **Transformation Analytics**: 4 interactive Chart.js visualizations plus cumulative completed/missed counts, current & best streaks, and 14-day routine pillar breakdowns.
- **Color-Coded Calendar & History**: Green (100%), Yellow (Partial), Red (0%), Grey (No Entry) with click-to-inspect detail drawer showing completed/missed tasks, weight, and notes.
- **Auto-Generated Weekly Reports**: Start/end weight, delta, task totals, consistency %, best & lowest day, achievements, improvement areas, and next-week coaching tips.
- **Settings & Reminders**: Editable profile (auto-recalculates AI plan), reminder schedules for 6 habits, password change, JSON data export, and account deletion.

## Quick Start

```bash
cd fittrack_ai
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

### Demo Account (Auto-Seeded)
- **Email**: `demo@fittrack.ai`
- **Password**: `FitTrack@2026`

Pre-loaded with 45 days of realistic weight logs, color-coded calendar history, custom habit items, and auto-generated weekly reports.

## Running Tests

```bash
pytest -v
```

## Project Structure

```
fittrack_ai/
├── app.py                  # Flask application factory
├── config.py               # Environment & test configuration
├── schema.sql              # Normalized SQLite schema + UNIQUE constraints
├── models.py               # Parameterized SQLite data access layer
├── routes/                 # Modular Flask blueprints
│   ├── main.py             # Landing, Dashboard, Calendar, Reports
│   ├── auth.py             # Register, Login, Logout, Profile Setup
│   ├── checklist.py        # Checklist page & AJAX CRUD endpoints
│   ├── weight.py           # Weight tracking & chart JSON API
│   ├── plans.py            # Workout Plan, Nutrition Plan, Regenerate
│   ├── analytics.py        # Analytics page & JSON API
│   └── settings.py         # Profile, Reminders, Password, Export
├── utils/
│   ├── auth.py             # Password hashing, CSRF, route decorators
│   ├── fitness_engine.py   # BMR/TDEE & safe AI plan/routine generator
│   ├── analytics.py        # Streaks, heatmap, weekly reports engine
│   └── seed.py             # Demo account seeder
├── templates/              # 13+ dark-theme Jinja2 templates
├── static/                 # CSS design system, Chart.js & app JS
└── tests/                  # End-to-end pytest test suite
```
