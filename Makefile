.PHONY: dev seed

PORT ?= 8001
VENV ?= .venv
UVICORN := $(VENV)/bin/uvicorn
VPY := $(VENV)/bin/python
SYS_PY := python3

# Prefer running via local virtualenv if present, fall back to system python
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
