# KanMind Backend

This snapshot sets up the Django project, the account and Kanban apps, and
the first database migration. It includes the Board, Task and Comment
models and registers them in Django admin.

## Start the project

Run these commands from the project directory with Python 3.12 or later.

```powershell
python -m venv env
.\env\Scripts\python.exe -m pip install -r requirements.txt
.\env\Scripts\python.exe manage.py migrate
.\env\Scripts\python.exe manage.py runserver
```

Open http://127.0.0.1:8000/admin/. Create a local admin account using
`manage.py createsuperuser`. On macOS or Linux, use `./env/bin/python`
in place of `.\env\Scripts\python.exe` after creating the environment.
