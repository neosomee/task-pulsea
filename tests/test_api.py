import os

os.environ["DATABASE_URL"] = "sqlite:///./test.db"

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from app.database import SessionLocal
from app.main import app
from app.models import Client, Membership, Visit


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    with SessionLocal() as db:
        db.query(Visit).delete()
        db.query(Membership).delete()
        db.query(Client).delete()
        db.commit()

    with TestClient(app) as test_client:
        yield test_client


def create_client(client: TestClient) -> int:
    response = client.post(
        "/clients",
        json={"name": "Иван Иванов", "phone": "+7 (999) 123-52-67"},
    )
    assert response.status_code == 201
    return response.json()["id"]


def test_duplicate_phone(client: TestClient) -> None:
    create_client(client)

    response = client.post(
        "/clients",
        json={"name": "Пётр Петров", "phone": "+79991235267"},
    )

    assert response.status_code == 409


def test_visits_limit(client: TestClient) -> None:
    client_id = create_client(client)
    client.post(f"/clients/{client_id}/memberships", json={"plan_id": 1})

    first = client.post(f"/clients/{client_id}/visits")
    second = client.post(f"/clients/{client_id}/visits")

    assert first.status_code == 201
    assert first.json()["remaining_visits"] == 0
    assert second.status_code == 400


def test_unlimited_membership(client: TestClient) -> None:
    client_id = create_client(client)
    client.post(f"/clients/{client_id}/memberships", json={"plan_id": 3})

    first = client.post(f"/clients/{client_id}/visits")
    second = client.post(f"/clients/{client_id}/visits")

    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["remaining_visits"] is None
    assert second.json()["remaining_visits"] is None


def test_second_membership(client: TestClient) -> None:
    client_id = create_client(client)
    client.post(f"/clients/{client_id}/memberships", json={"plan_id": 1})

    response = client.post(
        f"/clients/{client_id}/memberships",
        json={"plan_id": 2},
    )

    assert response.status_code == 409
