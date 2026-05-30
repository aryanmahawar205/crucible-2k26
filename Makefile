.PHONY: up down build logs migrate test seed test-upload leaderboard grafana

up:
	docker compose up --build -d

down:
	docker compose down -v

build:
	docker compose build

logs:
	docker compose logs -f backend botworker

migrate:
	docker compose exec backend alembic upgrade head

seed:
	docker compose exec backend python -m app.seed

test-upload:
	curl -X POST -H "Authorization: Bearer test_api_key_1" -F "code=@test_minio.py" -F "language=python" http://localhost:8000/api/v1/submissions

leaderboard:
	curl -s http://localhost:8000/api/v1/leaderboard | python3 -m json.tool

grafana:
	open http://localhost:3001

test:
	@echo "Running tests..."
	docker compose exec backend pytest
