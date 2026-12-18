# KanMind Backend

KanMind is a Django REST API for managing boards, tasks and comments.
See the [API documentation](https://cdn.developerakademie.com/courses/Backend/EndpointDoku/index.html?name=kanmind)
for the supported endpoints and request and response examples.

## Quickstart

You need Python 3.12 or newer. Open a terminal in the backend repository.

### Windows (PowerShell)

```powershell
python -m venv env
.\env\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

If PowerShell blocks the activation script, run the following command and
retry `Activate.ps1` in the same terminal.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
```

### macOS and Linux

```bash
python3 -m venv env
source env/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

The API is available at `http://127.0.0.1:8000/api/`.
The migration creates a local SQLite database (`db.sqlite3`).

## Authentication and access

- Use `POST /api/registration/` or `POST /api/login/` to obtain a token.
- Include `Authorization: Token <token>` in requests to protected endpoints.
- Include `members` as a list of user IDs when creating a board. An empty list
  is valid.
- Board owners can delete their boards. Board members can create and edit
  tasks and comment on them. Only the task creator or board owner can delete
  a task, and only the comment author can delete a comment.
- Removing board members also clears their task assignments and review roles.

## Optional demo data

Run `python manage.py seed_demo` to create a sample account, board, tasks and
comment in development mode. You can log in with `guest@kanmind.local` and
password `KanMind-Demo-2026!`. Repeating the command keeps the existing demo
board.

## Django admin

Create a superuser in the active virtual environment.

```bash
python manage.py createsuperuser
```

Open `http://127.0.0.1:8000/admin/` and sign in to manage users, boards, tasks
and comments.

## Tests

```bash
python manage.py check
python manage.py test
```

The tests use a separate database and cover API responses, validation and
permissions.

## Configuration

See `.env.example` for the supported environment variables. Django reads
these variables from the process environment. For deployment, set
`DJANGO_DEBUG=0`, provide a private `DJANGO_SECRET_KEY`, configure
`DJANGO_ALLOWED_HOSTS` and `KANMIND_FRONTEND_ORIGINS`, and use HTTPS.
