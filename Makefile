.PHONY: dev seed frontend-install frontend-dev test test-frontend \
        docker-build docker-up docker-down docker-logs \
        fly-deploy fly-logs

PORT ?= 8001
VENV ?= .venv
UVICORN := $(VENV)/bin/uvicorn
VPY := $(VENV)/bin/python
SYS_PY := python3

# Backend: Prefer running via local virtualenv if present, fall back to system python
dev:
	@if [ -x "$(UVICORN)" ]; then \
		$(UVICORN) app.main:app --reload --port $(PORT); \
	else \
		$(SYS_PY) -m uvicorn app.main:app --reload --port $(PORT); \
	fi

seed:
	@if [ -x "$(VPY)" ]; then \
		$(VPY) -m scripts.seed; \
	else \
		$(SYS_PY) -m scripts.seed; \
	fi

# Frontend
frontend-install:
	cd frontend && npm install

frontend-dev:
	cd frontend && npm run dev

# Tests
test:
	$(VPY) -m pytest tests/ -v

test-frontend:
	cd frontend && npm test

# Docker
docker-build:
	docker compose build

docker-up:
	docker compose up -d

docker-down:
	docker compose down

docker-logs:
	docker compose logs -f

# Fly.io
fly-deploy:
	fly deploy

fly-logs:
	fly logs
