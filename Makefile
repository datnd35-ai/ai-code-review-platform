SHELL := /bin/zsh

.PHONY: up down logs backend-test backend-lint backend-format engine-test frontend-install

up:
	docker compose up --build -d

down:
	docker compose down --remove-orphans

logs:
	docker compose logs -f --tail=100

backend-test:
	docker compose run --rm backend pytest

backend-lint:
	docker compose run --rm backend ruff check app tests

backend-format:
	docker compose run --rm backend ruff format app tests

engine-test:
	docker compose run --rm ai-agent-engine pytest

frontend-install:
	cd frontend/angular-app && npm install
