# KanMind Backend

A Django REST API for boards, tasks and comments. It implements the
[Developer Akademie endpoint specification](https://cdn.developerakademie.com/courses/Backend/EndpointDoku/index.html?name=kanmind)
and works with the separate course frontend.

## Start the backend

You need Python 3.12 or newer and a terminal in this repository. On Windows,
run the following in PowerShell.

```powershell
python -m venv env
.\env\Scripts\python.exe -m pip install -r requirements.txt
.\env\Scripts\python.exe manage.py migrate
.\env\Scripts\python.exe manage.py runserver
```

On macOS or Linux, create the environment with `python3 -m venv env`. Use
`./env/bin/python` in place of `.\env\Scripts\python.exe` in the other commands.

The server starts at `http://127.0.0.1:8000`. Keep its terminal open while
using the API. SQLite creates the local file `db.sqlite3` during migration.

## Connect the course frontend

1. Open the separate frontend folder in VS Code. In `shared/js/config.js`, set
   `API_BASE_URL` to `http://127.0.0.1:8000/api/`.
2. Open the frontend's root `index.html` with Live Server on port 5500.
3. Register a user, log in, and create a board. Add your own account to the
   board members if you want to create or edit its tasks.

For the optional Guest Login flow, run
`.\env\Scripts\python.exe manage.py seed_demo`. Set `GUEST_LOGIN` in the
frontend config to email `guest@kanmind.local` and password
`KanMind-Demo-2026!`. The command creates a board with example tasks and a
comment. Running it again keeps an existing demo board. Use this account for
local development.

Live Server can use either `http://127.0.0.1:5500` or
`http://localhost:5500`. For another frontend address, set
`KANMIND_FRONTEND_ORIGINS` to the required origins, separated by commas,
before starting Django. See `.env.example` for the variable names. Django reads these settings
from the process environment.

If another project already uses these ports, run Django on port 8001 and
serve the separate frontend on port 5501. In the backend terminal, use:

```powershell
$env:KANMIND_FRONTEND_ORIGINS = "http://127.0.0.1:5501,http://localhost:5501"
.\env\Scripts\python.exe manage.py runserver 127.0.0.1:8001
```

In the frontend folder, run `python -m http.server 5501 --bind 127.0.0.1`,
set `API_BASE_URL` to `http://127.0.0.1:8001/api/`, and open
`http://127.0.0.1:5501/`.

## Try the API

- Use `POST /api/registration/` or `POST /api/login/` to get a token.
- Send that token in the header `Authorization: Token <token>` for boards,
  tasks, comments and email lookups.
- When creating a board, include `members` as a list of user IDs. Use `[]`
  if the board starts without members.
- The board owner manages deletion. A board member can work on its tasks and
  create comments. Task deletion is limited to its creator or the board owner.
  A comment can be deleted by its author.
- Replacing the board membership also clears task assignments and review roles
  for users removed from the board.

See the endpoint specification above for request fields and response examples.

## Django admin and tests

```powershell
.\env\Scripts\python.exe manage.py createsuperuser
.\env\Scripts\python.exe manage.py check
.\env\Scripts\python.exe manage.py test
```

Open `http://127.0.0.1:8000/admin/` and sign in with the superuser. The local
tests use a separate database and cover API responses, validation and access.

## Follow a request through the code

| File | Responsibility |
| --- | --- |
| `core/urls.py` | Sends requests with the `/api/` prefix to an app. |
| `auth_app/api/` | Validates registration and login and issues tokens. |
| `kanban_app/models.py` | Defines the board, task and comment tables. |
| `kanban_app/api/urls.py` | Matches endpoint paths and HTTP methods. |
| `kanban_app/api/views.py` | Runs the request and returns the response. |
| `kanban_app/api/serializers.py` | Validates input and defines output fields. |
| `kanban_app/api/permissions.py` | Checks who may access or change data. |
| `kanban_app/migrations/` | Creates the tables when you run `migrate`. |

For a deployment, set `DJANGO_DEBUG=0`, supply a private
`DJANGO_SECRET_KEY`, and configure `DJANGO_ALLOWED_HOSTS` and
`KANMIND_FRONTEND_ORIGINS` for the deployment. Use HTTPS for token
authentication outside local development.
