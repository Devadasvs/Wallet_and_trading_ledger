import os
import uuid

# Point the app at a throwaway database *before* app settings are imported.
# Environment variables take priority over values in backend/.env.
os.environ["DB_NAME"] = os.environ.get("TEST_DB_NAME", "wallet_test")
os.environ.setdefault("MONGO_URI", "mongodb://localhost:27017/?directConnection=true")
os.environ.setdefault("JWT_SECRET", "test-only-secret-0123456789abcdef0123456789abcdef")

import pytest  # noqa: E402
from asgi_lifespan import LifespanManager  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.main import app  # noqa: E402

PASSWORD = "S3cure-pass"


@pytest.fixture
async def client():
    """HTTP client for the app, with a fresh Mongo client per test.

    ASGITransport doesn't run startup/shutdown on its own, so LifespanManager
    runs the lifespan (Mongo connection + indexes). The test database is
    dropped after every test.
    """
    if not settings.db_name.endswith("_test"):
        pytest.exit("Refusing to run tests against a non-test database", returncode=1)

    async with LifespanManager(app) as manager:
        transport = ASGITransport(app=manager.app)
        async with AsyncClient(transport=transport, base_url="http://test") as c:
            yield c
        await app.state.mongo_client.drop_database(settings.db_name)


async def register_and_login(client: AsyncClient) -> dict:
    email = f"user-{uuid.uuid4().hex[:10]}@example.com"
    res = await client.post(
        "/auth/register", json={"name": "Test User", "email": email, "password": PASSWORD}
    )
    assert res.status_code == 201, res.text

    res = await client.post("/auth/login", json={"email": email, "password": PASSWORD})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


@pytest.fixture
async def auth_headers(client):
    return await register_and_login(client)
