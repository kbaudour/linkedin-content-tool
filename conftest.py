# conftest.py — pytest configuration
# This file's presence at the project root causes pytest to add the project
# root to sys.path, enabling imports like `import config` from tests/.
#
# load_dotenv is patched to a no-op for the entire test session so that the
# real .env file on disk does not interfere with tests that deliberately remove
# environment variables (e.g. test_missing_env_var_raises).
#
# Stub values for all required env vars are set by default so that a bare
# `import config` or `from config import RSS_FEEDS` always succeeds unless a
# test explicitly deletes those vars via monkeypatch.
import pytest
from unittest.mock import patch

_STUB_ENV = {
    "ANTHROPIC_API_KEY": "stub-anthropic-key",
    "NOTION_API_KEY": "stub-notion-key",
    "NOTION_DATABASE_ID": "stub-db-id",
}


@pytest.fixture(autouse=True)
def patch_load_dotenv(monkeypatch):
    """Prevent load_dotenv from reading the real .env file during tests.
    Also seeds stub env vars so config can always be imported unless a test
    explicitly removes them.
    """
    for key, value in _STUB_ENV.items():
        monkeypatch.setenv(key, value)
    with patch("dotenv.load_dotenv", return_value=False), \
         patch("config.load_dotenv", return_value=False):
        yield
