.PHONY: up down logs test integration load lint

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f --tail=200

test:
	cd apps/api && PYTHONPATH=../common:. pytest tests

integration:
	./scripts/integration-test.sh

lint:
	cd apps/frontend && npm install && npm run lint && npm run typecheck

load:
	k6 run scripts/load-test.js
