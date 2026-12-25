"""Test environment. Runs before any `app` import, so it decides which services tests can reach.

By default nothing here can touch a live service: backend/.env is ignored, provider keys are
dummies, and all model traffic goes to a local fake. Set RUN_LIVE_TESTS=1 to run only the tests
marked `live`, which use the real keys in backend/.env.
"""

import os
import socket
import uuid
from urllib.parse import urlsplit, urlunsplit

import pytest

LIVE = os.environ.get("RUN_LIVE_TESTS") == "1"
TEST_POSTGRES_URL = os.environ.get("TEST_POSTGRES_URL", "")
TEST_DATABASE = f"autorag_test_{uuid.uuid4().hex[:12]}"


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


GATEWAY_PORT = _free_port()

if not LIVE:
    if TEST_POSTGRES_URL:
        database_url = urlunsplit(urlsplit(TEST_POSTGRES_URL)._replace(path=f"/{TEST_DATABASE}"))
    else:
        database_url = "postgresql://unused@127.0.0.1:1/unused"
    gateway = f"http://127.0.0.1:{GATEWAY_PORT}"
    os.environ.update(
        AUTORAG_SKIP_DOTENV="1",
        ENV="local",
        POSTGRES_URL=database_url,
        SUPABASE_URL="",
        SUPABASE_SERVICE_ROLE_KEY="",
        GOOGLE_API_KEY="",
        OPENAI_API_KEY="test",
        OPENAI_BASE_URL=f"{gateway}/v1",
        COHERE_API_KEY="test",
        CO_API_URL=gateway,
        LANGFUSE_PUBLIC_KEY="",
        LANGFUSE_SECRET_KEY="",
        LANGFUSE_TRACING_ENABLED="false",
    )


def pytest_collection_modifyitems(items):
    for item in items:
        is_live = item.get_closest_marker("live") is not None
        if is_live and not LIVE:
            item.add_marker(pytest.mark.skip(reason="calls paid APIs; set RUN_LIVE_TESTS=1"))
        elif LIVE and not is_live:
            item.add_marker(pytest.mark.skip(reason="RUN_LIVE_TESTS=1 runs only live tests"))


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"
