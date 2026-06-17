import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from main import app
from database import Base, get_db

TEST_DATABASE_URL = "sqlite:///./test.db"

test_engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_and_teardown():
    Base.metadata.create_all(bind=test_engine)
    yield
    Base.metadata.drop_all(bind=test_engine)


client = TestClient(app)


def test_shorten_url():
    response = client.post("/shorten", json={"url": "https://example.com"})
    assert response.status_code == 200
    data = response.json()
    assert "short_code" in data
    assert data["original_url"] == "https://example.com"


def test_get_url_db_then_cache():
    shorten_response = client.post("/shorten", json={"url": "https://test.com"})
    code = shorten_response.json()["short_code"]

    first_get = client.get(f"/{code}")
    assert first_get.status_code == 200
    assert first_get.json()["source"] == "db"

    second_get = client.get(f"/{code}")
    assert second_get.status_code == 200
    assert second_get.json()["source"] == "cache"


def test_get_nonexistent_code():
    response = client.get("/doesnotexist")
    assert response.status_code == 404


def test_list_urls():
    client.post("/shorten", json={"url": "https://a.com"})
    client.post("/shorten", json={"url": "https://b.com"})

    response = client.get("/urls")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2


def test_delete_url():
    shorten_response = client.post("/shorten", json={"url": "https://delete-me.com"})
    code = shorten_response.json()["short_code"]

    delete_response = client.delete(f"/{code}")
    assert delete_response.status_code == 200

    get_response = client.get(f"/{code}")
    assert get_response.status_code == 404


def test_delete_invalidates_cache():
    shorten_response = client.post("/shorten", json={"url": "https://cache-test.com"})
    code = shorten_response.json()["short_code"]

    client.get(f"/{code}")
    client.delete(f"/{code}")

    get_response = client.get(f"/{code}")
    assert get_response.status_code == 404