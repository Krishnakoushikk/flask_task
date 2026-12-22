import os
import sqlite3
from contextlib import closing, contextmanager

from flask import Flask, current_app, jsonify, request, url_for


@contextmanager
def get_db_connection():
    connection = sqlite3.connect(current_app.config["DATABASE"])
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=os.environ.get(
            "TASKS_DATABASE",
            os.path.join(app.instance_path, "tasks.sqlite3"),
        ),
    )

    if test_config:
        app.config.update(test_config)

    database = app.config["DATABASE"]
    if database != ":memory:":
        os.makedirs(os.path.dirname(os.path.abspath(database)), exist_ok=True)

    with closing(sqlite3.connect(database)) as connection:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 0
                        CHECK (completed IN (0, 1))
                )
                """
            )

    def task_to_dict(row):
        return {
            "id": row["id"],
            "title": row["title"],
            "completed": bool(row["completed"]),
        }

    def read_json_object():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return None, (jsonify(error="Request body must be a JSON object"), 400)
        return data, None

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/tasks")
    def get_tasks():
        with get_db_connection() as connection:
            rows = connection.execute(
                "SELECT id, title, completed FROM tasks ORDER BY id"
            ).fetchall()
        return jsonify([task_to_dict(row) for row in rows])

    @app.get("/tasks/<int:task_id>")
    def get_task(task_id):
        with get_db_connection() as connection:
            row = connection.execute(
                "SELECT id, title, completed FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()
        if row is None:
            return jsonify(error="Task not found"), 404
        return jsonify(task_to_dict(row))

    @app.post("/tasks")
    def create_task():
        data, error = read_json_object()
        if error:
            return error

        title = data.get("title")
        if not isinstance(title, str) or not title.strip():
            return jsonify(error="A non-empty string title is required"), 400

        completed = data.get("completed", False)
        if not isinstance(completed, bool):
            return jsonify(error="completed must be a boolean"), 400

        with get_db_connection() as connection:
            cursor = connection.execute(
                "INSERT INTO tasks (title, completed) VALUES (?, ?)",
                (title.strip(), int(completed)),
            )
            task_id = cursor.lastrowid
            row = connection.execute(
                "SELECT id, title, completed FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()

        return (
            jsonify(task_to_dict(row)),
            201,
            {"Location": url_for("get_task", task_id=task_id)},
        )

    @app.put("/tasks/<int:task_id>")
    def update_task(task_id):
        data, error = read_json_object()
        if error:
            return error
        if not data:
            return jsonify(error="At least one task field must be provided"), 400

        allowed_fields = {"title", "completed"}
        if not set(data).issubset(allowed_fields):
            return jsonify(error="Only title and completed may be updated"), 400

        if "title" in data:
            title = data["title"]
            if not isinstance(title, str) or not title.strip():
                return jsonify(error="title must be a non-empty string"), 400
            data["title"] = title.strip()

        if "completed" in data and not isinstance(data["completed"], bool):
            return jsonify(error="completed must be a boolean"), 400

        assignments = []
        values = []
        if "title" in data:
            assignments.append("title = ?")
            values.append(data["title"])
        if "completed" in data:
            assignments.append("completed = ?")
            values.append(int(data["completed"]))
        values.append(task_id)

        with get_db_connection() as connection:
            cursor = connection.execute(
                "UPDATE tasks SET "
                + ", ".join(assignments)
                + " WHERE id = ?",
                values,
            )
            if cursor.rowcount == 0:
                return jsonify(error="Task not found"), 404
            row = connection.execute(
                "SELECT id, title, completed FROM tasks WHERE id = ?",
                (task_id,),
            ).fetchone()

        return jsonify(task_to_dict(row))

    @app.delete("/tasks/<int:task_id>")
    def delete_task(task_id):
        with get_db_connection() as connection:
            cursor = connection.execute(
                "DELETE FROM tasks WHERE id = ?",
                (task_id,),
            )
        if cursor.rowcount == 0:
            return jsonify(error="Task not found"), 404
        return "", 204

    @app.errorhandler(404)
    def not_found(_error):
        return jsonify(error="Not found"), 404

    @app.errorhandler(405)
    def method_not_allowed(_error):
        return jsonify(error="Method not allowed"), 405

    return app


app = create_app()


if __name__ == "__main__":
    app.run()
