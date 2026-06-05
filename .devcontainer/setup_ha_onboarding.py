#!/usr/bin/env python3
"""
Pre-configure HA onboarding and create admin/admin for the dev container.
Idempotent: skips files that already exist.
"""
import base64
import json
import os
import uuid

import bcrypt

STORAGE = "/config/.storage"
os.makedirs(STORAGE, exist_ok=True)


def save(key, version, minor, data):
    path = os.path.join(STORAGE, key)
    if os.path.exists(path):
        print(f"  {key}: already exists, skipping")
        return
    with open(path, "w") as f:
        json.dump(
            {"version": version, "minor_version": minor, "key": key, "data": data},
            f,
            indent=2,
        )
    print(f"  {key}: created")


# ── Mark onboarding complete (version matches STORAGE_VERSION = 4) ────────────
save("onboarding", 4, 1, {
    "done": ["user", "core_config", "analytics", "integration"],
})

# ── User + credential records (version matches STORAGE_VERSION = 1) ───────────
uid  = uuid.uuid4().hex
crid = uuid.uuid4().hex

save("auth", 1, 1, {
    "users": [{
        "id": uid,
        "group_ids": ["system-admin"],
        "local_only": False,
        "name": "admin",
        "is_new": False,
        "is_active": True,
        "is_owner": True,
        "system_generated": False,
    }],
    "groups": [],
    "credentials": [{
        "id": crid,
        "is_new": False,
        "auth_provider_type": "homeassistant",
        "auth_provider_id": None,
        "data": {"username": "admin"},
        "user_id": uid,
    }],
    "refresh_tokens": [],
})

# ── Bcrypt password — HA stores bcrypt hash as base64 (see providers/homeassistant.py:197) ──
pw_hash = base64.b64encode(
    bcrypt.hashpw(b"admin", bcrypt.gensalt(rounds=12))
).decode()

save("auth_provider.homeassistant", 1, 1, {
    "users": [{"username": "admin", "password": pw_hash}],
})

print("HA onboarding pre-configured — login: admin / admin")
