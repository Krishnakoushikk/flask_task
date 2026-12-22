# Task Manager API

A small Flask REST API backed by SQLite.

## Run

```powershell
python -m pip install -r requirements.txt
python app.py
```

By default, the database is created at `instance/tasks.sqlite3`. To use another
database file, set the `TASKS_DATABASE` environment variable in your application
setup, or change the `DATABASE` value in `create_app`. SQLite is used directly
so you can replace the connection and SQL in `app.py` with your preferred
database driver and schema.

## Endpoints

| Method | Path | Behavior |
| --- | --- | --- |
| GET | `/health` | Returns `{"status": "ok"}` |
| GET | `/tasks` | Returns all tasks |
| GET | `/tasks/<task_id>` | Returns one task |
| POST | `/tasks` | Creates a task; returns `201` |
| PUT | `/tasks/<task_id>` | Updates the supplied task fields |
| DELETE | `/tasks/<task_id>` | Deletes a task |

Task fields are `id` (integer), `title` (non-empty string), and `completed`
(boolean, defaulting to `false`). POST requires `title`; `completed` is
optional. PUT accepts `title`, `completed`, or both. Requests must contain a
JSON object. Invalid input returns `400`, and a missing task returns `404`.

Example create request:

```json
{
  "title": "Write API documentation"
}
```
