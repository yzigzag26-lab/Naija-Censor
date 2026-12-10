.PHONY: help setup backend frontend test test-backend test-frontend build seed sync refresh clean

PY := backend/.venv/bin/python
PIP := backend/.venv/bin/pip

help:
	@echo "NaijaCensor — Nigeria Live Demographic Intelligence Engine"
	@echo ""
	@echo "  make setup      install backend (venv) + frontend (npm) dependencies"
	@echo "  make backend    run FastAPI on :8000"
	@echo "  make frontend   run Next.js on :3000"
	@echo "  make test       run backend tests + the frontend hydration check"
	@echo "  make build      production build of the frontend"
	@echo "  make seed       bootstrap the database (idempotent)"
	@echo "  make sync       trigger the ingestion pipeline via the API"
	@echo "  make refresh    re-pull UN/World Bank members into the calibration dataset"
	@echo "  make clean      remove caches and the local SQLite database"

setup:
	python3 -m venv backend/.venv
	$(PIP) install --quiet --upgrade pip
	$(PIP) install --quiet -r backend/requirements.txt
	cd frontend && npm install

backend:
	cd backend && PYTHONPATH=. .venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

frontend:
	cd frontend && BACKEND_URL=http://127.0.0.1:8000 npx next dev -H 0.0.0.0 -p 3000

test: test-backend test-frontend

test-backend:
	cd backend && .venv/bin/python -m pytest -q

test-frontend:
	cd frontend && npm run test:hydration

build:
	cd frontend && npm run build

seed:
	cd backend && PYTHONPATH=. .venv/bin/python -m app.seed

sync:
	curl -s -X POST http://127.0.0.1:8000/api/v1/internal/sync | head -c 1200; echo

refresh:
	cd backend && .venv/bin/python scripts/refresh_calibration.py

clean:
	rm -rf frontend/.next backend/.pytest_cache
	find backend -name '__pycache__' -type d -prune -exec rm -rf {} +
	rm -f backend/data/*.db
