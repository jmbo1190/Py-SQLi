"""
run_web_app_example.py

Run the original web_app_example.py without modifying it or duplicating the
SQL string. This runner:
- Imports the original module and reuses its Flask app/route
- Injects Flask's request/session into the module's globals
- Patches web_app_example.pymysql.connect to use real PyMySQL with credentials
  from environment variables (MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB)
- Seeds a demo users table in your MySQL database
- Wraps the original view to produce a HTTP response

Usage:
  export MYSQL_HOST=127.0.0.1
  export MYSQL_PORT=3306
  export MYSQL_USER=pyuser
  export MYSQL_PASSWORD=pysecret
  export MYSQL_DB=py_sqli
  source .venv/bin/activate
  pip install PyMySQL
  python run_web_app_example.py
Then visit: http://127.0.0.1:5000/?username=alice&password=password123
Try injection: username=' OR 1=1 --&password=anything
"""

import os
from types import SimpleNamespace
from typing import Protocol, Any, cast
from flask import Flask, request, session, jsonify, render_template_string
import pymysql

import web_app_example as w_module


class _WebModule(Protocol):
    app: Flask
    login: Any
    request: Any
    session: Any
    pymysql: Any


w = cast(_WebModule, w_module)


# --- Inject Flask proxies into the original module's global namespace ---
w.request = request
w.session = session

# --- Patch web_app_example.pymysql.connect to use real MySQL with env creds ---
def _connect_wrapper(*_args, **_kwargs):
    host = os.environ.get("MYSQL_HOST", "127.0.0.1")
    port = int(os.environ.get("MYSQL_PORT", "3306"))
    user = os.environ.get("MYSQL_USER")
    password = os.environ.get("MYSQL_PASSWORD")
    database = os.environ.get("MYSQL_DB")

    if user is None or password is None or database is None:
        raise RuntimeError(
            "Missing MySQL environment configuration. Please set MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DB."
        )

    return pymysql.connect(
        host=host,
        port=port,
        user=user,
        password=password,
        db=database,
        cursorclass=pymysql.cursors.Cursor,
    )

w.pymysql = SimpleNamespace(connect=_connect_wrapper)


def _seed_mysql():
    conn = _connect_wrapper()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    username VARCHAR(255) UNIQUE NOT NULL,
                    password VARCHAR(255) NOT NULL
                ) ENGINE=InnoDB
                """
            )
            # Use INSERT IGNORE to avoid duplicates if rerun
            cur.execute(
                "INSERT IGNORE INTO users (username, password) VALUES (%s, %s)",
                ("alice", "password123"),
            )
            cur.execute(
                "INSERT IGNORE INTO users (username, password) VALUES (%s, %s)",
                ("bob", "hunter2"),
            )
        conn.commit()
    finally:
        conn.close()


_seed_mysql()

# Ensure a secret key for session usage
if not getattr(w.app, "secret_key", None):
    w.app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-only-change-me")


# Wrap the original view function so we can return a response without changing it
_original_login = w.login

def _login_wrapper():
    user = request.values.get("username")
    pwd = request.values.get("password")

    # Show a tiny form if parameters are not provided (avoid TypeError inside original)
    if user is None or pwd is None:
        return render_template_string(
            """
            <!doctype html>
            <h1>web_app_example.py runner</h1>
            <p>This executes the original vulnerable code without changing it.</p>
            <form method="get">
              <label>Username <input name="username" placeholder="alice"></label><br>
              <label>Password <input name="password" placeholder="password123"></label><br>
              <button type="submit">Login</button>
            </form>
            <p>Try injection in username: <code>' OR 1=1 #</code> with any password.</p>
            """
        )

    # Call the original function to execute its DB logic (vulnerable SQL)
    # It doesn't return a response; we return one here based on session state.
    _original_login()

    if "logged_user" in session:
        return jsonify({"ok": True, "message": f"Logged in as {session['logged_user']} (vulnerable)"})
    else:
        return jsonify({"ok": False, "message": "Invalid credentials (vulnerable)"}), 401


# Replace the route handler for "/" with our wrapper
w.app.view_functions["login"] = _login_wrapper


if __name__ == "__main__":
    # In containers, bind to all interfaces and disable the debug reloader
    w.app.run(host="0.0.0.0", port=5050, debug=False, use_reloader=False)
