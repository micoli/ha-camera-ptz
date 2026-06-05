SHELL := /bin/bash
NODE_VERSION := 22.15.0
NVM_SH         := $(HOME)/.nvm/nvm.sh
CONTAINER_NAME := camera-ptz-dev

USE_NODE := [ -s "$(NVM_SH)" ] && { . $(NVM_SH); nvm use $(NODE_VERSION); };
DOCKER_CHECK := docker inspect $(CONTAINER_NAME) > /dev/null 2>&1 || { echo "Container $(CONTAINER_NAME) not running, run make start-dev-container first"; exit 1; }

install-node:
	if [ -s "$(NVM_SH)" ]; then . $(NVM_SH); nvm install $(NODE_VERSION); else echo "nvm not found, install Node $(NODE_VERSION) manually"; fi

install-dev-container:
	$(USE_NODE) npm install -g @devcontainers/cli

start-dev-container:
	mkdir -p config
	$(USE_NODE) \
	  if docker inspect $(CONTAINER_NAME) > /dev/null 2>&1; then docker restart $(CONTAINER_NAME); else devcontainer up --workspace-folder .; fi

start-home-assistant:
	@$(DOCKER_CHECK)
	docker exec $(CONTAINER_NAME) pgrep -f "homeassistant" > /dev/null 2>&1 && docker exec $(CONTAINER_NAME) pkill -f "homeassistant" || true
	docker exec -d $(CONTAINER_NAME) python3 -m homeassistant --config /config

log-home-assistant:
	@$(DOCKER_CHECK)
	docker exec $(CONTAINER_NAME) tail -f /config/home-assistant.log

restart: start-dev-container start-home-assistant

test:
	@$(DOCKER_CHECK)
	docker cp requirements-test.txt $(CONTAINER_NAME):/tmp/requirements-test.txt
	docker exec $(CONTAINER_NAME) bash -c "cd /config && pip install -q -r /tmp/requirements-test.txt && PYTHONPATH=/config python3 -m pytest /config/tests -v"

