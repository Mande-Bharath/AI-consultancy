.PHONY: up down test lint typecheck

up:
	docker compose up --build

down:
	docker compose down

test:
	docker compose run --rm task1 pytest
	docker compose run --rm task2 npm test -- --run
	docker compose run --rm task3 pytest

lint:
	docker compose run --rm task1 ruff check src tests
	docker compose run --rm task2 npm run lint
	docker compose run --rm task3 ruff check src tests

typecheck:
	docker compose run --rm task1 mypy src
	docker compose run --rm task2 npm run typecheck
	docker compose run --rm task3 mypy src
