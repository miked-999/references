.PHONY: dev fmt lint seed

PORT ?= 8001

dev:
	uvicorn app.main:app --reload --port $(PORT)

seed:
	python3 -m scripts.seed
