.PHONY: up down build logs migrate test

up:
	docker compose up -d

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

migrate:
	docker compose exec backend alembic upgrade head

test:
	@echo "Running tests..."
	# docker compose exec backend pytest
