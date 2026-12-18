# Habit Tracker Server

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00)
![SQLite](https://img.shields.io/badge/SQLite-default-003B57?logo=sqlite&logoColor=white)
![Tests](https://img.shields.io/badge/tests-58%20passing-brightgreen)

REST API for a habit tracker. It stores habits and the days they were completed, and works out the numbers a good habit app needs: current streaks, progress toward a weekly goal, rest days that protect a streak, and a warning when a weekly goal is about to slip away.

The web app that uses it lives in [habit-tracker-client](https://github.com/ShreyaDhaytonde2309/habit-tracker-client).

## Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [How the numbers are worked out](#how-the-numbers-are-worked-out)
- [Tech stack](#tech-stack)
- [Getting started](#getting-started)
- [Configuration](#configuration)
- [API reference](#api-reference)
- [Data model](#data-model)
- [Testing](#testing)
- [Project structure](#project-structure)
- [Compatibility with the client](#compatibility-with-the-client)
- [Troubleshooting](#troubleshooting)
- [Contributing](#contributing)

## Overview

Each habit has a name, a category, a weekly target (1 to 7 days) and optional notes. Marking a habit done records a completion for today. From those completions the API returns a ready-to-display summary with every habit: its streak, how many days it was done this week, the full list of completed days and whether it is at risk.

## Features

- **Habits with categories**, weekly targets and notes, plus archiving instead of deleting
- **One-tap completion** that is safe to repeat: completing twice in a day records one completion
- **Streaks** with a day of grace, so a streak is not lost until a full day has passed with nothing
- **Freeze days** (rest days) that protect a streak without counting as a completion
- **At-risk flag** for habits that need every remaining day of the week to reach their target
- **Overall statistics**: habits, done today, active streaks, best streak, total completions, weekly completion rate and a count per category
- **Category listing** and filtering
- **CORS control** through an environment variable
- **58 automated tests** covering both the rules and the HTTP API

## Architecture

```mermaid
flowchart LR
    Client["Web client"] -->|JSON over HTTP| Router["Habits router<br/>app/api/habits.py"]
    Router --> Service["Habit service<br/>app/services/habit_service.py"]
    Service --> Models["SQLAlchemy models<br/>Habit, Completion, Skip"]
    Models --> DB[("SQLite or another<br/>SQLAlchemy database")]
    Router -.->|validates input and output| Schemas["Pydantic schemas<br/>app/schemas.py"]
```

- **Router**: parses requests, returns 404 or 409 when needed, and turns each habit into a summary.
- **Service**: all rules live here (streaks, weeks, freezes, at risk, statistics), so they can be tested without HTTP.
- **Models**: three tables, created automatically when the app starts.

## How the numbers are worked out

All calculations use the server's current local date.

### Streak

A streak is the number of days with a completion in an unbroken run that ends today or yesterday.

- If today is done (or frozen), counting starts today. Otherwise, if yesterday is done (or frozen), counting starts yesterday. If neither is, the streak is 0, so a habit is only lost after a whole day passes with nothing.
- Counting goes backwards one day at a time and stops at the first day that has neither a completion nor a freeze.
- A frozen day does not add to the streak, and does not break it either. The count pauses across it.

| Completed | Frozen | Today | Streak |
|---|---|---|---|
| Mon, Tue, Wed | | Wed | 3 |
| Mon, Tue, Wed | | Thu | 3 (grace day) |
| Mon, Tue, Wed | | Fri | 0 |
| Mon, Wed | Tue | Wed | 2 |
| Mon, Tue | Wed | Wed | 2 |

### Weekly progress

Weeks start on Monday. `completed_this_week` counts completions from that Monday up to and including today.

### Freeze (rest day)

A freeze marks today as a deliberate rest day.

- You cannot freeze a day you already completed (HTTP 409).
- Completing a habit that is frozen today removes the freeze, because a real completion is better than a rest day.
- Freezing twice is harmless. Unfreezing a day that is not frozen is also harmless.

### At risk

A habit is `at_risk` when reaching its weekly target now needs every remaining day of the week, today included. It is never at risk once it is done today or the target is already met.

```
remaining_needed = target_per_week - completed_this_week
days_left        = 7 - today's weekday   (Monday = 0, so Monday has 7 left)
at_risk          = not done today and remaining_needed >= days_left
```

For example, on a Saturday there are 2 days left. A habit with a target of 7 and 5 done needs both, so it is at risk. With 6 done it only needs one of the two, so it is not.

### Statistics

Statistics cover active (non-archived) habits only. `weekly_completion_rate` is the total of this week's completions divided by the total of the weekly targets, as a rounded percentage.

## Tech stack

| Area | Technology |
|---|---|
| Framework | FastAPI, served by Uvicorn |
| Database access | SQLAlchemy 2.0 |
| Validation and settings | Pydantic 2, pydantic-settings |
| Default database | SQLite |
| Tests | pytest, httpx (through FastAPI's test client) |

## Getting started

### Prerequisites

- Python 3.10 or newer

### Install and run

```bash
git clone https://github.com/ShreyaDhaytonde2309/habit-tracker-server.git
cd habit-tracker-server
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
```

The API is at `http://localhost:8000` and interactive documentation is at `http://localhost:8000/docs`.

```bash
curl http://localhost:8000/health
```

```json
{ "status": "ok" }
```

For production, install `requirements.txt` instead, which leaves out the test tools.

### Use it with the client

Start the [client](https://github.com/ShreyaDhaytonde2309/habit-tracker-client) on `http://localhost:3000`. That origin is already allowed by CORS.

## Configuration

Settings are read from environment variables. A `.env` file is not loaded, so export the values in your shell or set them in your hosting platform.

```bash
DB_URL=sqlite:///./habits.db uvicorn app.main:app --reload
```

| Variable | Default | Description |
|---|---|---|
| `DB_URL` | `sqlite:////tmp/habits.db` | SQLAlchemy database URL |
| `CORS_ORIGINS` | `["http://localhost:3000", "https://habit-tracker-client-five.vercel.app"]` | Origins allowed to call the API, as a JSON list |

Notes:

- The default database is a SQLite file in `/tmp`, which is cleared on reboot and on most hosting platforms. Set `DB_URL` to a durable location, for example `sqlite:///./habits.db`. Another SQLAlchemy URL may work with its driver installed, but only SQLite is tested here.
- `CORS_ORIGINS` must be valid JSON, for example `CORS_ORIGINS=["http://localhost:3000","https://my-app.example.com"]`.
- Tables are created on start-up. There are no migrations, so adding a column to an existing database needs a manual change.

## API reference

Interactive documentation: `/docs`. Request and response bodies are JSON. Weekday, streak and today's status are based on the server's date.

| Method and path | Description |
|---|---|
| `GET /health` | Health check |
| `GET /habits` | List habits with their summaries |
| `GET /habits/categories` | List the categories in use |
| `GET /habits/stats` | Overall statistics |
| `POST /habits` | Create a habit |
| `PATCH /habits/{id}` | Update a habit |
| `DELETE /habits/{id}` | Delete a habit and its history |
| `POST /habits/{id}/complete` | Mark done for today |
| `POST /habits/{id}/skip` | Freeze today |
| `DELETE /habits/{id}/skip` | Remove today's freeze |

### The habit summary

Every endpoint that returns a habit uses this shape.

| Field | Description |
|---|---|
| `id`, `name`, `category`, `notes` | Habit details. `notes` can be `null` |
| `target_per_week` | Weekly goal, 1 to 7 |
| `archived` | Hidden from the default list and statistics |
| `completed_this_week` | Completions since Monday |
| `streak` | Current streak in days |
| `completed_today`, `skipped_today` | Today's status |
| `completed_days`, `skipped_days` | Every completed and frozen date, oldest first |
| `at_risk` | See [At risk](#at-risk) |

### Create a habit

```bash
curl -X POST http://localhost:8000/habits \
  -H "Content-Type: application/json" \
  -d '{"name":"Read 20 pages","category":"Learning","target_per_week":5,"notes":"Before bed"}'
```

| Field | Required | Rules |
|---|---|---|
| `name` | yes | 1 to 200 characters |
| `category` | no | 1 to 50 characters, default `General` |
| `target_per_week` | no | 1 to 7, default `7` |
| `notes` | no | Up to 1000 characters |

Response `201`:

```json
{
  "id": 1,
  "name": "Read 20 pages",
  "category": "Learning",
  "target_per_week": 5,
  "notes": "Before bed",
  "archived": false,
  "completed_this_week": 0,
  "streak": 0,
  "completed_today": false,
  "completed_days": [],
  "skipped_today": false,
  "skipped_days": [],
  "at_risk": true
}
```

### List habits

```bash
curl "http://localhost:8000/habits?category=Learning&include_archived=false"
```

| Query parameter | Description |
|---|---|
| `category` | Only habits in this category |
| `include_archived` | `true` to include archived habits. Default `false` |

Habits are ordered by creation.

### Complete today

```bash
curl -X POST http://localhost:8000/habits/1/complete
```

```json
{
  "id": 1,
  "name": "Read 20 pages",
  "category": "Learning",
  "target_per_week": 5,
  "notes": "Before bed",
  "archived": false,
  "completed_this_week": 1,
  "streak": 1,
  "completed_today": true,
  "completed_days": ["2026-12-18"],
  "skipped_today": false,
  "skipped_days": [],
  "at_risk": false
}
```

Calling it again the same day changes nothing.

### Freeze and unfreeze today

```bash
curl -X POST http://localhost:8000/habits/2/skip
curl -X DELETE http://localhost:8000/habits/2/skip
```

Freezing a habit that is already completed today returns `409`:

```json
{ "detail": "Habit is already completed today -- nothing to freeze." }
```

### Update a habit

```bash
curl -X PATCH http://localhost:8000/habits/1 \
  -H "Content-Type: application/json" \
  -d '{"archived":true}'
```

Any of `name`, `category`, `target_per_week`, `notes` and `archived` can be sent. Fields that are left out, or sent as `null`, stay unchanged. Completions are kept when a habit is archived.

### Delete a habit

```bash
curl -X DELETE http://localhost:8000/habits/1
```

Returns `204` with no body. The habit's completions and freezes are deleted with it.

### Statistics

```bash
curl http://localhost:8000/habits/stats
```

```json
{
  "total_habits": 2,
  "completed_today": 1,
  "skipped_today": 1,
  "active_streaks": 1,
  "best_streak": 1,
  "total_completions": 1,
  "weekly_completion_rate": 8,
  "by_category": { "Learning": 1, "General": 1 }
}
```

### Errors

| Status | When |
|---|---|
| `404` | The habit does not exist: `{"detail": "Habit not found"}` |
| `409` | Freezing a habit that is already completed today |
| `422` | Invalid input, such as an empty name or a `target_per_week` outside 1 to 7. The body lists each problem |

## Data model

```mermaid
erDiagram
    HABITS ||--o{ COMPLETIONS : has
    HABITS ||--o{ SKIPS : has
    HABITS {
        int id PK
        string name
        string category
        int target_per_week
        string notes
        bool archived
    }
    COMPLETIONS {
        int id PK
        int habit_id FK
        date day
    }
    SKIPS {
        int id PK
        int habit_id FK
        date day
    }
```

- `completions` and `skips` each have a unique constraint on `(habit_id, day)`, so a day can be completed or frozen at most once.
- Completing a frozen day deletes the freeze, and freezing a completed day is refused, so a day is never both.
- Deleting a habit deletes its completions and freezes.

## Testing

```bash
pytest
```

58 tests run against an in-memory SQLite database, so they never touch your data.

| File | Covers |
|---|---|
| `tests/test_habit_service.py` | Streaks with grace and frozen days, week boundaries, the at-risk rule |
| `tests/test_habits_api.py` | Every endpoint, validation errors, 404 and 409 responses, statistics, categories, partial updates and freezes |

## Project structure

```
app/
├── main.py                  App, CORS, router and health check
├── config.py                Settings (DB_URL, CORS_ORIGINS)
├── database.py              Engine, session and the get_db dependency
├── schemas.py               Request and response models
├── models/
│   └── habit.py             Habit, Completion and Skip tables
├── api/
│   └── habits.py            Habit endpoints
└── services/
    └── habit_service.py     Habit rules and calculations
tests/
├── conftest.py              In-memory database and test client
├── test_habit_service.py
└── test_habits_api.py
```

## Compatibility with the client

The client's habit cards also offer a priority level, pinning and a longest streak, and its statistics page shows a pinned count and a breakdown by priority. This server does not store or return those yet: there are no `priority`, `pinned` or `longest_streak` fields, `pinned_count` and `by_priority` are not in the statistics, and `GET /habits` has no `priority` filter. Unknown fields sent by the client are ignored, so most of the client works, but those settings are not saved, and the client's statistics page fails to render when `by_priority` is missing.

## Troubleshooting

| Problem | Fix |
|---|---|
| Habits disappear after a restart or redeploy | The default database is in `/tmp`. Set `DB_URL` to a persistent location |
| The browser reports a CORS error | Add the client's origin to `CORS_ORIGINS` as a JSON list |
| Startup fails with a settings validation error | `CORS_ORIGINS` is not valid JSON. Use double quotes inside a list |
| `TypeError: unsupported operand type(s) for \|` | Python is older than 3.10. Use 3.10 or newer |
| `409` when freezing | The habit is already completed today. Freezing only applies to days with no completion |
| A habit's streak dropped to 0 | Both today and yesterday had neither a completion nor a freeze |
| A new column does not appear | Tables are only created, never altered. Add the column to the database yourself or start from a new database |

## Contributing

Work happens on short-lived branches named `feature/<area>`, `fix/<topic>` or `docs/<topic>` and lands on `main` through pull requests. Run `pytest` before opening one, and add a test next to the behaviour you change.
