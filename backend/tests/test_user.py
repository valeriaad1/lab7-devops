import os

os.environ.setdefault("DB_ADDR", "localhost")
os.environ.setdefault("DB_USER", "postgres")
os.environ.setdefault("DB_PASSWORD", "postgres")
os.environ.setdefault("DB_NAME", "test_db")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from user_backend.__main__ import app
from user_backend.models.base import Base
from user_backend.models.user import User
import importlib
user_router = importlib.import_module("user_backend.routers.user")


@pytest.fixture
def client(monkeypatch):
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    Base.metadata.create_all(bind=engine)

    class TestDatabase:
        def __enter__(self):
            self.db = TestingSessionLocal()
            return self.db

        def __exit__(self, exc_type, exc_value, traceback):
            if exc_type is None:
                self.db.commit()
            else:
                self.db.rollback()
            self.db.close()

    monkeypatch.setattr(user_router, "Database", TestDatabase)

    with TestClient(app) as test_client:
        yield test_client

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def test_create_user(client):
    response = client.post(
        "/api/v1/users/",
        json={"name": "Ivan", "age": 20, "male": True},
    )

    assert response.status_code == 201
    assert response.json() == 1


def test_get_user(client):
    create_response = client.post(
        "/api/v1/users/",
        json={"name": "Ivan", "age": 20, "male": True},
    )
    user_id = create_response.json()

    response = client.get(f"/api/v1/users/{user_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Ivan"
    assert response.json()["age"] == 20


def test_get_nonexistent_user(client):
    response = client.get("/api/v1/users/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_update_user(client):
    create_response = client.post(
        "/api/v1/users/",
        json={"name": "Ivan", "age": 20, "male": True},
    )
    user_id = create_response.json()

    response = client.put(
        f"/api/v1/users/{user_id}",
        json={"name": "Petr", "age": 25},
    )

    assert response.status_code == 204

    updated_response = client.get(f"/api/v1/users/{user_id}")
    assert updated_response.json()["name"] == "Petr"
    assert updated_response.json()["age"] == 25


def test_delete_user(client):
    create_response = client.post(
        "/api/v1/users/",
        json={"name": "Ivan", "age": 20, "male": True},
    )
    user_id = create_response.json()

    response = client.delete(
        "/api/v1/users",
        params={"user_id": user_id},
    )

    assert response.status_code == 204

    get_response = client.get(f"/api/v1/users/{user_id}")
    assert get_response.status_code == 404


def test_create_user_without_age(client):
    response = client.post(
        "/api/v1/users/",
        json={"name": "Ivan"},
    )

    assert response.status_code == 422
