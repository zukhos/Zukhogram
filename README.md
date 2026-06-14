# Zukhogram

Zukhogram is an early FastAPI messenger prototype with a simple web client.

The code is intentionally readable and split into backend/frontend parts so it can grow later:
JWT auth, password hashing, nginx, WebSocket live chat, calls, or a native client can be added without rewriting everything.

## Current Features

- Register and log in with nickname and password.
- View registered users.
- Send text messages.
- Send files and folders.
- Store uploaded files on the server.
- Download attachments.
- Export your mail as a ZIP archive.
- Run locally or publicly.
- Keep `test_server.py` for checking whether port forwarding works.

## Project Structure

```text
backend/                         FastAPI app, SQLAlchemy models, API routes
frontend/                        HTML/CSS/JS client
server_data/                     Local uploads and exports, ignored by git
startZukhogramServerLocal.py     Local server on 127.0.0.1
startZukhogramServerPublic.py    Public server on 0.0.0.0 with UPnP port forwarding
initZukhogramDatabase.py         Creates PostgreSQL database/tables
probros.py                       UPnP port forwarding helper
test_server.py                   Tiny test server for public reachability checks
get_users.py                     Debug helper for local user inspection
```

## PostgreSQL

PostgreSQL must be installed and running separately.

Create your local config from the example:

```powershell
copy .env.example .env
```

Edit `.env` and set your real PostgreSQL password:

```text
ZUKHOGRAM_DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@127.0.0.1:5432/zukhogram
ZUKHOGRAM_DATA_DIR=server_data
ZUKHOGRAM_MAX_UPLOAD_MB=1024
```

Create the database and tables:

```powershell
.\.venv\Scripts\python.exe initZukhogramDatabase.py
```

## Run

Local server:

```powershell
.\.venv\Scripts\python.exe startZukhogramServerLocal.py
```

Public server with UPnP port forwarding:

```powershell
.\.venv\Scripts\python.exe startZukhogramServerPublic.py
```

Test server for port forwarding:

```powershell
.\.venv\Scripts\python.exe test_server.py
```

Run only port forwarding:

```powershell
.\.venv\Scripts\python.exe probros.py
```

## Development Notes

This is a starter version. Passwords are currently stored as plain text on purpose because the first version is intentionally simple. Before real use, add password hashing, JWT or another secure session mechanism, HTTPS/nginx, and proper access controls.
