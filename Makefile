SHELL := /bin/bash
.ONESHELL:

.PHONY: help build up down logs curl-vuln curl-safe test wait-app bandit bandit-local bandit-json bandit-sarif

help:
	@echo "Targets:"
	@echo "  build     - Build app image"
	@echo "  up        - Start MySQL and app via docker-compose"
	@echo "  down      - Stop and remove containers"
	@echo "  logs      - Tail app logs"
	@echo "  curl-vuln - Demo SQLi against original vulnerable route"
	@echo "  curl-safe - Example of safe payload blocked (if safe route exists)"
	@echo "  test      - Run integration test against running app"
	@echo "  bandit    - Run Bandit SAST scan inside app container"
	@echo "  bandit-local - Run Bandit locally (non-failing) using a throwaway container"
	@echo "  bandit-json  - Write JSON report to reports/bandit.json (non-failing)"
	@echo "  bandit-sarif - Write SARIF report to reports/bandit.sarif (non-failing)"

build:
	docker compose build

up:
	docker compose up -d
	@echo "Waiting for app on http://127.0.0.1:5050 ..."
	@sleep 2

down:
	docker compose down -v

logs:
	docker compose logs -f app

curl-vuln:
	curl "http://127.0.0.1:5050/?username=%27%20OR%201%3D1%20%23&password=anything" || true

curl-safe:
	curl "http://127.0.0.1:5050/login_safe?username=%27%20OR%201%3D1%20%23&password=anything" || true

wait-app: up
	# Poll the app from inside the container until it is ready (max ~60s)
	docker compose exec -T app python scripts/wait_app.py

test: wait-app
	# Run tests inside the app container (works cross-platform)
	docker compose exec -T app pytest -q tests/test_integration.py

bandit: up
	# Run Bandit against the vulnerable file (and the repo) inside the app container
	docker compose exec -T app bandit -c bandit.yaml -r web_app_example.py
	docker compose exec -T app bandit -c bandit.yaml -r .

bandit-local:
	# Run Bandit using a slim Python container mounting the current directory
	docker run --rm -v $$PWD:/work -w /work python:3.11-slim bash -lc "pip install --no-cache-dir bandit && bandit -c bandit.yaml -r web_app_example.py --exit-zero && bandit -c bandit.yaml -r . --exit-zero"

bandit-json:
	@mkdir -p reports
	# Generate a non-failing JSON report locally
	docker run --rm -v $$PWD:/work -w /work python:3.11-slim bash -lc "pip install --no-cache-dir bandit && bandit -c bandit.yaml -r . -f json -o reports/bandit.json --exit-zero"
	@echo "Wrote reports/bandit.json"

bandit-sarif:
	@mkdir -p reports
	# Generate a non-failing SARIF report locally (for code scanning UIs)
	docker run --rm -v $$PWD:/work -w /work python:3.11-slim bash -lc "pip install --no-cache-dir bandit && bandit -c bandit.yaml -r . -f sarif -o reports/bandit.sarif --exit-zero"
	@echo "Wrote reports/bandit.sarif"
