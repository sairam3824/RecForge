COMPOSE=docker compose -f infra/docker-compose.yml

.PHONY: up down build logs seed train test-api test-web restart-api restart-web health clean

build:
	$(COMPOSE) build

up:
	$(COMPOSE) up --build

up-d:
	$(COMPOSE) up --build -d

down:
	$(COMPOSE) down

clean:
	$(COMPOSE) down -v --remove-orphans

logs:
	$(COMPOSE) logs -f --tail=150

seed:
	$(COMPOSE) exec api python apps/api/scripts/seed_demo.py

train:
	$(COMPOSE) exec api python apps/api/scripts/train_models.py

test-api:
	$(COMPOSE) exec api pytest

test-web:
	$(COMPOSE) exec web npm test

restart-api:
	$(COMPOSE) restart api

restart-web:
	$(COMPOSE) restart web

health:
	@curl -s http://localhost:8000/health | python3 -m json.tool

setup: up-d
	@echo "Waiting for services to be ready..."
	@sleep 8
	$(COMPOSE) exec api python apps/api/scripts/seed_demo.py
	$(COMPOSE) exec api python apps/api/scripts/train_models.py
	@echo "RecForge is ready at http://localhost:3100"

