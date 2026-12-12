"""Shared pytest fixtures: every test gets a fresh, seeded temporary database."""

import pytest

import db.database as database
from db.seed_data import seed_database


@pytest.fixture(autouse=True)
def test_db(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DB_PATH", str(tmp_path / "test.db"))
    seed_database(reset=True)
    yield


# User IDs from seed order: 1-2 admins, then Priya=3, Rahul=4, Ananya=5, Arjun=6
ADMIN = (1, "admin")
PRIYA = (3, "customer")
RAHUL = (4, "customer")
ANANYA = (5, "customer")
ARJUN = (6, "customer")
