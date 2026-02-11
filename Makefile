SHELL := /bin/bash
NVM_DIR ?= $(HOME)/.nvm
NVM_USE = if [ -s "$(NVM_DIR)/nvm.sh" ]; then . "$(NVM_DIR)/nvm.sh"; nvm use . --silent; fi

.PHONY: lint format format-check typecheck test build ci up \
	frontend-install frontend-lint frontend-format frontend-format-check frontend-typecheck frontend-build \
	backend-install backend-lint backend-format backend-format-check backend-test

frontend-install:
	cd ligretto-frontend && $(NVM_USE) && npm install

backend-install:
	python -m pip install -e ./ligretto-api[dev]

frontend-lint:
	cd ligretto-frontend && $(NVM_USE) && npm run lint

frontend-format:
	cd ligretto-frontend && $(NVM_USE) && npm run format

frontend-format-check:
	cd ligretto-frontend && $(NVM_USE) && npm run format:check

frontend-typecheck:
	cd ligretto-frontend && $(NVM_USE) && npm run typecheck

frontend-build:
	cd ligretto-frontend && $(NVM_USE) && npm run build

backend-lint:
	ruff check ligretto-api

backend-format:
	ruff format ligretto-api

backend-format-check:
	ruff format --check ligretto-api

backend-test:
	pytest ligretto-api/src/tests

lint: backend-lint frontend-lint

format: backend-format frontend-format

format-check: backend-format-check frontend-format-check

typecheck: frontend-typecheck

test: backend-test

build: frontend-build

ci: format-check lint typecheck test build

up:
	docker compose up --build
