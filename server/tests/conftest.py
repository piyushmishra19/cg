import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.init_db import ROLE_DEFINITIONS, seed_demo_data
from app.db.session import Base, get_db
from app.models import Role
from main import app

TEST_DATABASE_URL = "sqlite://"


@pytest.fixture
def db_engine():
    engine = create_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    db = testing_session()
    try:
        for name, description in ROLE_DEFINITIONS:
            db.add(Role(name=name, description=description))
        db.commit()
        seed_demo_data(db)
    finally:
        db.close()

    yield engine, testing_session
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client(db_engine):
    _engine, testing_session = db_engine

    def override_get_db():
        session = testing_session()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def db_session(db_engine):
    _engine, testing_session = db_engine
    session = testing_session()
    try:
        yield session
    finally:
        session.close()


def login(client: TestClient, email: str = "patient@caregate.demo", password: str = "demo1234") -> str:
    response = client.post("/api/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["data"]["token"]


def auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}
