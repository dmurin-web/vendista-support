.PHONY: up down logs pull-model psql etl-wiki etl-all

up:
	docker compose up -d --build

down:
	docker compose down

logs:
	docker compose logs -f --tail=200

pull-model:
	docker compose run --rm ollama-pull

psql:
	docker compose exec postgres psql -U postgres -d vendista_support

etl-wiki:
	docker compose --profile etl run --rm etl python etl_wiki.py

etl-all:
	docker compose --profile etl run --rm etl