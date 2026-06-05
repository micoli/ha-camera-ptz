#!/usr/bin/env bash
set -e

echo "==> Création du config dir si absent"
mkdir -p /config/custom_components

echo "==> Installation des dépendances HA (premiers imports)"
python3 -m homeassistant --config /config --script ensure_config

echo "==> Pré-configuration onboarding (admin/admin)"
python3 /workspaces/camera-ptz/.devcontainer/setup_ha_onboarding.py

echo "==> Done."