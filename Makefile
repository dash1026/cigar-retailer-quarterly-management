COMPOSE=docker compose

dev:
	$(COMPOSE) -f docker-compose.dev.yml up --build
build:
	$(COMPOSE) build
up:
	$(COMPOSE) up -d
down:
	$(COMPOSE) down
restart:
	$(COMPOSE) restart
logs:
	$(COMPOSE) logs -f
migrate:
	$(COMPOSE) run --rm backend alembic upgrade head
test:
	cd backend && pytest
lint:
	cd backend && ruff check app tests && mypy app
backup:
	bash deploy/scripts/backup-db.sh && bash deploy/scripts/backup-files.sh

