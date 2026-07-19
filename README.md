# Campus Events — Fullstack Flask App

A small fullstack app: users sign up, log in, post campus events, and RSVP to each other's events.

**Stack:** Flask (backend + REST API) + SQLAlchemy + SQLite (database) + vanilla HTML/CSS/JS (frontend, talks to the API via `fetch`).

## What it demonstrates

- A real database with relationships: `User` → `Event` → `RSVP` (one-to-many, many-to-many via a join table)
- Password hashing and session-based authentication (`werkzeug.security`, Flask sessions)
- A REST API (`/api/...` routes returning JSON) separate from the page route
- A frontend that never touches the database directly — it only calls the API
- Authorization logic (only an event's creator can delete it)

## Setup

**1. Install dependencies** (from inside this folder):
```bash
pip install -r requirements.txt --break-system-packages
```
(Drop `--break-system-packages` if you're using a virtual environment instead.)

**2. Run the server:**
```bash
python3 app.py
```

**3. Open your browser to:**
```
http://127.0.0.1:5000
```

The SQLite database file (`campus_events.db`) is created automatically on first run, right in this folder.

## How it works

- **Sign up / log in** on the landing screen. Sessions are stored in a secure cookie, so refreshing the page keeps you logged in.
- **Post an event** with a title, date, time, and optional location/description.
- **RSVP** to any event (including your own) — the button toggles between "RSVP" and "I'm going ✓".
- **Delete** only appears on events you created.

## Project structure

```
campus-events/
├── app.py                 # Flask app: models, auth, REST API routes
├── requirements.txt
├── templates/
│   └── index.html         # single page, rendered by Flask
└── static/
    ├── css/style.css
    └── js/script.js        # all frontend logic — calls the API via fetch()
```

## API reference

| Method | Route                    | Auth required | Description                       |
|--------|---------------------------|:---:|-----------------------------------|
| POST   | `/api/register`           |  | Create an account, logs you in    |
| POST   | `/api/login`              |  | Log in                            |
| POST   | `/api/logout`             | ✓ | Log out                           |
| GET    | `/api/me`                 | ✓ | Get the current logged-in user    |
| GET    | `/api/events`             |  | List all events                   |
| POST   | `/api/events`             | ✓ | Create an event                   |
| DELETE | `/api/events/<id>`        | ✓ | Delete an event (creator only)    |
| POST   | `/api/events/<id>/rsvp`   | ✓ | Toggle your RSVP on an event      |

## Notes for extending it (good for a writeup or next iteration)

- Passwords are hashed, but the `SECRET_KEY` in `app.py` is a placeholder — in a real deployment it should come from an environment variable.
- The database is SQLite for simplicity; swapping to Postgres would just mean changing `SQLALCHEMY_DATABASE_URI`.
- There's no pagination on `/api/events` — fine at small scale, but worth mentioning as a limitation if this goes in a report.
