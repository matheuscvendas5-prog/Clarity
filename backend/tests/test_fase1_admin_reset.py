"""Fase 1, item 5 — reset de emergência do admin (ADMIN_RESET_PASSWORD).

Runs in-process against an in-memory MongoDB (mongomock), because it needs to control the
environment variables of the app itself. No real database or running backend is required.
"""

import logging
from datetime import datetime

import pytest

mongomock_motor = pytest.importorskip("mongomock_motor")

import lib.auth as auth  # noqa: E402

ADMIN = "admin-reset@example.com"
RESET_VALUE = "valor-de-reset-so-de-teste"


@pytest.fixture
def fake_db(monkeypatch):
    database = mongomock_motor.AsyncMongoMockClient()["clarity_reset_test"]
    monkeypatch.setattr(auth, "db", database)
    monkeypatch.setattr(auth, "_admin_reset_checked", False)
    monkeypatch.setenv("ADMIN_EMAIL", f"{ADMIN}, outra-admin@example.com")
    monkeypatch.delenv("ADMIN_RESET_PASSWORD", raising=False)
    return database


async def _create_admin(database, password: str = "SenhaOriginal123") -> None:
    await database.users.insert_one(
        {"id": "admin-1", "email": ADMIN, "name": "Admin", "password_hash": auth.hash_password(password), "created_at": datetime.utcnow()}
    )
    await database.sessions.insert_one({"token_hash": "abc", "user_id": "admin-1"})
    await database.sessions.insert_one({"token_hash": "other", "user_id": "someone-else"})


async def test_nothing_happens_without_the_variable(fake_db):
    await _create_admin(fake_db)
    assert await auth.apply_admin_reset() is False
    user = await fake_db.users.find_one({"id": "admin-1"})
    assert auth.verify_password("SenhaOriginal123", user["password_hash"])
    assert await fake_db.sessions.count_documents({"user_id": "admin-1"}) == 1


async def test_reset_replaces_password_ends_sessions_and_forces_change(fake_db, monkeypatch, caplog):
    await _create_admin(fake_db)
    monkeypatch.setenv("ADMIN_RESET_PASSWORD", RESET_VALUE)
    with caplog.at_level(logging.DEBUG):
        assert await auth.apply_admin_reset() is True

    user = await fake_db.users.find_one({"id": "admin-1"})
    assert auth.verify_password(RESET_VALUE, user["password_hash"])
    assert not auth.verify_password("SenhaOriginal123", user["password_hash"])
    assert user["must_change_password"] is True
    assert RESET_VALUE not in str(user)  # only the bcrypt hash is stored
    assert await fake_db.sessions.count_documents({"user_id": "admin-1"}) == 0
    assert await fake_db.sessions.count_documents({"user_id": "someone-else"}) == 1  # other users untouched

    assert "senha do admin redefinida" in caplog.text
    assert RESET_VALUE not in caplog.text
    marker = await fake_db.auth_migrations.find_one({"name": "admin_reset_password"})
    assert RESET_VALUE not in str(marker)


async def test_reset_is_applied_only_once_per_value(fake_db, monkeypatch):
    await _create_admin(fake_db)
    monkeypatch.setenv("ADMIN_RESET_PASSWORD", RESET_VALUE)
    assert await auth.apply_admin_reset() is True

    # the admin logs in and creates a new password; the variable is still set on the server
    await fake_db.users.update_one({"id": "admin-1"}, {"$set": {"password_hash": auth.hash_password("SenhaNovaDoAdmin1"), "must_change_password": False}})
    await fake_db.sessions.insert_one({"token_hash": "new", "user_id": "admin-1"})

    # every new start of the app (force_check simulates a fresh process) must leave the account alone
    for _ in range(3):
        assert await auth.apply_admin_reset(force_check=True) is False
    user = await fake_db.users.find_one({"id": "admin-1"})
    assert auth.verify_password("SenhaNovaDoAdmin1", user["password_hash"])
    assert user["must_change_password"] is False
    assert await fake_db.sessions.count_documents({"user_id": "admin-1"}) == 1

    # a different value is a new emergency: it applies again
    monkeypatch.setenv("ADMIN_RESET_PASSWORD", "outro-valor-de-reset-teste")
    assert await auth.apply_admin_reset(force_check=True) is True


async def test_short_value_is_ignored(fake_db, monkeypatch):
    await _create_admin(fake_db)
    monkeypatch.setenv("ADMIN_RESET_PASSWORD", "curta")
    assert await auth.apply_admin_reset() is False
    user = await fake_db.users.find_one({"id": "admin-1"})
    assert auth.verify_password("SenhaOriginal123", user["password_hash"])


async def test_reset_waits_for_the_admin_account_to_exist(fake_db, monkeypatch):
    monkeypatch.setenv("ADMIN_RESET_PASSWORD", RESET_VALUE)
    assert await auth.apply_admin_reset() is False  # no account yet: nothing marked as done
    await _create_admin(fake_db)
    assert await auth.apply_admin_reset() is True


async def test_reset_never_touches_non_admin_accounts(fake_db, monkeypatch):
    await fake_db.users.insert_one({"id": "u-1", "email": "vendedor@example.com", "password_hash": auth.hash_password("SenhaDoVendedor1"), "created_at": datetime.utcnow()})
    monkeypatch.setenv("ADMIN_RESET_PASSWORD", RESET_VALUE)
    await auth.apply_admin_reset()
    user = await fake_db.users.find_one({"id": "u-1"})
    assert auth.verify_password("SenhaDoVendedor1", user["password_hash"]) and "must_change_password" not in user
