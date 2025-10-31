"""
demo_app.py

Runnable example of a vulnerable Flask web application that demonstrates
SQL Injection via string-concatenated queries, plus a safe implementation
using parameterized queries. This version uses SQLite for zero-setup.

The original file web_app_example.py is kept unchanged for static analysis (Bandit).
"""

from flask import Flask, request, session, jsonify, render_template_string
import os
import sqlite3


app = Flask(__name__)
# Secret key for sessions: read from env when available (dev fallback only)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-only-change-me")

DB_PATH = os.path.join(os.path.dirname(__file__), "demo.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create a tiny users table and seed a couple of rows."""
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
        """
    )
    # Seed demo users if they don't exist
    cur.execute(
        "INSERT OR IGNORE INTO users (username, password) VALUES (?, ?)",
        ("alice", "password123"),
    )
    cur.execute(
        "INSERT OR IGNORE INTO users (username, password) VALUES (?, ?)",
        ("bob", "hunter2"),
    )
    conn.commit()
    conn.close()


@app.before_first_request
def setup():
    init_db()


@app.route("/")
def index():
    return render_template_string(
        """
        <!doctype html>
        <html>
          <head>
            <meta charset="utf-8" />
            <title>SQL Injection Demo</title>
            <style>
              body { font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; margin: 2rem; }
              h1 { margin-top: 0; }
              form { margin: 1rem 0; padding: 1rem; border: 1px solid #ddd; border-radius: 8px; max-width: 480px; }
              label { display: block; margin: .25rem 0; font-weight: 600; }
              input { display: block; margin: .25rem 0 .75rem; padding: .5rem; width: 100%; }
              code { background: #f6f8fa; padding: .1rem .3rem; border-radius: 4px; }
              .hint { color: #555; font-size: .9rem; }
            </style>
          </head>
          <body>
            <h1>SQL Injection Demo</h1>
            <p>This app intentionally contains a vulnerable login endpoint to show how SQL injection works. Use only in a local, disposable environment.</p>

            <h2>Vulnerable login (GET)</h2>
            <form method="get" action="/login_vuln">
              <label for="vuser">Username</label>
              <input id="vuser" name="username" placeholder="alice" />
              <label for="vpass">Password</label>
              <input id="vpass" name="password" placeholder="password123" />
              <button type="submit">Login (vulnerable)</button>
            </form>
            <p class="hint">Try an injection in the username field like <code>' OR 1=1 --</code> with any password to bypass authentication.</p>

            <h2>Safe login (GET)</h2>
            <form method="get" action="/login_safe">
              <label for="suser">Username</label>
              <input id="suser" name="username" placeholder="alice" />
              <label for="spass">Password</label>
              <input id="spass" name="password" placeholder="password123" />
              <button type="submit">Login (safe)</button>
            </form>

            <p class="hint">Seed users: <code>alice/password123</code>, <code>bob/hunter2</code></p>
          </body>
        </html>
        """
    )


@app.route("/login_vuln", methods=["GET", "POST"])
def login_vuln():
    # Intentionally vulnerable: concatenates raw user input into SQL string
    username = request.values.get("username", "")
    password = request.values.get("password", "")

    conn = get_db()
    cur = conn.cursor()

    sql = (
        "SELECT * FROM users WHERE username = '" + username + "' AND password = '" + password + "'"
    )

    try:
        cur.execute(sql)
        record = cur.fetchone()
    except sqlite3.Error as e:
        conn.close()
        return jsonify({"ok": False, "error": str(e), "query": sql}), 400
    finally:
        conn.close()

    if record:
        session["logged_user"] = username
        return jsonify({"ok": True, "message": f"Logged in as {username} (vulnerable)", "query": sql})
    else:
        return jsonify({"ok": False, "message": "Invalid credentials (vulnerable)", "query": sql}), 401


@app.route("/login_safe", methods=["GET", "POST"])
def login_safe():
    # Safe version: uses parameterized query
    username = request.values.get("username", "")
    password = request.values.get("password", "")

    conn = get_db()
    cur = conn.cursor()
    sql = "SELECT * FROM users WHERE username = ? AND password = ?"
    cur.execute(sql, (username, password))
    record = cur.fetchone()
    conn.close()

    if record:
        session["logged_user"] = username
        return jsonify({"ok": True, "message": f"Logged in as {username} (safe)"})
    else:
        return jsonify({"ok": False, "message": "Invalid credentials (safe)"}), 401


if __name__ == "__main__":
    # Start the dev server
    app.run(host="127.0.0.1", port=5000, debug=True)
