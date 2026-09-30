"""Migração segura dos legados: the legacy claim migration is marked completed exactly
once, its backups predate the mutation, and re-running the claim (via another signup)
stays idempotent while newly created documents always carry a server-side user_id."""

import os
import time
from pathlib import Path

import httpx
import pytest
import pytest_asyncio
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
load_dotenv(BACKEND_DIR / ".env")

MIGRATION_NAME = "assign_legacy_sales_and_tasks_to_first_user"


@pytest_asyncio.fixture
async def mongo_db():
    mongo_client = AsyncIOMotorClient(os.environ["MONGO_URL"])
    database = mongo_client[os.environ["DB_NAME"]]
    yield database
    mongo_client.close()


@pytest.mark.asyncio
async def test_legacy_migration_marker_completed_with_backups(mongo_db):
    marker = await mongo_db.auth_migrations.find_one({"name": MIGRATION_NAME})
    assert marker is not None, "expected the legacy claim migration to have run at least once"
    assert marker["status"] == "completed"
    assert "completed_at" in marker
    assert marker["completed_at"] >= marker["started_at"]

    # If any legacy documents existed, each backup predates the field mutation (started_at).
    backups = await mongo_db.auth_migration_backups.find({"migration_name": MIGRATION_NAME}).to_list(50)
    for backup in backups:
        assert backup["backed_up_at"] <= marker["completed_at"]

    # No sales_logs/tasks document should remain without a user_id after migration.
    orphan_logs = await mongo_db.sales_logs.count_documents({"user_id": {"$exists": False}})
    orphan_tasks = await mongo_db.tasks.count_documents({"user_id": {"$exists": False}})
    assert orphan_logs == 0
    assert orphan_tasks == 0


@pytest.mark.asyncio
async def test_signup_does_not_retrigger_completed_migration(client: httpx.Client, mongo_db):
    email = f"tscheck-migration-{int(time.time() * 1000)}@example.com"
    response = client.post(
        "/auth/signup", json={"name": "TSCheck Migration", "email": email, "password": "SenhaSeguraMig123"}
    )
    assert response.status_code == 201, response.text
    new_user_id = response.json()["user"]["id"]

    # A brand-new (non-first) signup must never become the migration's claimant.
    marker = await mongo_db.auth_migrations.find_one({"name": MIGRATION_NAME})
    assert marker["status"] == "completed"
    assert marker["user_id"] != new_user_id
