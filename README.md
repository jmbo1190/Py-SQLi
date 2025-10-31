# SQL Injection Demo (Flask + SQLite)

This repo contains:
- An intentionally vulnerable login (string-concatenated SQL) for demonstration
- A safe login (parameterized SQL) in a separate demo app
- A runner that executes the original vulnerable code against a real MySQL DB (no code changes)

Seed users:
- alice / password123
- bob / hunter2

## Quick start

1) Create a virtualenv and install deps

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2) (Optional) Set a secret key for Flask sessions

```bash
export FLASK_SECRET_KEY=$(python - <<'PY'
import secrets; print(secrets.token_hex(16))
PY
)
```

3) Run the demo server (SQLite)

```bash
python demo_app.py
```

Open http://127.0.0.1:5050 in your browser.

If you only want to scan the intentionally vulnerable source from the lab (not runnable), use Bandit on `web_app_example.py`.

## Demonstrate SQL Injection

- Vulnerable login: submit username `' OR 1=1 #` and any password.
  - You should see a successful login with the raw query in the JSON response.
- Safe login: the same payload will fail because parameters are used.

You can also use curl:

```bash
# Vulnerable (bypass)
curl "http://127.0.0.1:5050/login_vuln?username=%27%20OR%201%3D1%20%23&password=anything"

# Safe (blocked)
curl "http://127.0.0.1:5050/login_safe?username=%27%20OR%201%3D1%20%23&password=anything"
```

## Notes

- Database file `demo.db` is created automatically on first request and seeded with two users.
- This is for educational use locally. Do not deploy insecure code.

## Docker/Compose

You can run everything with Docker, including MySQL:

```bash
cp .env.example .env  # optional; compose uses sensible defaults if missing
docker compose up --build -d
# View logs
docker compose logs -f app
```

Open http://127.0.0.1:5050 and test injection:

```bash
make curl-vuln   # vulnerable (bypass)
make curl-safe   # safe (blocked) - only if using demo_app.py
```

Stop and clean up:

```bash
docker compose down -v
## Makefile targets

Common targets:

```bash
make build      # build the app image
make up         # start MySQL and the app via docker compose
make logs       # tail app logs
make wait-app   # wait until app is ready (used by test)
make test       # run the integration test inside the app container
make bandit     # strict Bandit scan inside the app container (fails on findings)
make bandit-local  # non-failing Bandit scan in a throwaway container
make bandit-json   # write Bandit JSON report to reports/bandit.json (non-failing)
make bandit-sarif  # write Bandit SARIF report to reports/bandit.sarif (non-failing)
make down       # stop and remove containers & volumes
```

Notes:
- `make bandit` is "strict": it runs Bandit in the app container and will exit non‑zero on findings (it scans `web_app_example.py` first, then the repo).
- `make bandit-local` is "non‑failing": it runs Bandit with `--exit-zero` in a fresh Python container and shows all findings without failing your shell.
- Because `make bandit` stops failing early when it finds the intentional SQLi in `web_app_example.py`, you may see fewer lines of output than `make bandit-local`, which continues and reports additional issues (e.g., dev-server settings, test asserts).
- We use `bandit.yaml` to exclude virtualenvs and caches so scans stay focused on repo source files.

## Runner against MySQL (original vulnerable code)

The file `run_web_app_example.py` runs the original `web_app_example.py` without modifying its code or duplicating the SQL. It wires Flask request/session and connects to MySQL via environment variables, then returns JSON responses.

In Docker (recommended):

```bash
docker compose up --build -d
make test   # optional: run the integration test
```

Manual curl:

```bash
curl "http://127.0.0.1:5050/?username=alice&password=password123"     # success
curl "http://127.0.0.1:5050/?username=%27%20OR%201%3D1%20%23&password=anything"  # bypass
```

```
