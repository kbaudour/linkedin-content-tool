import os
import pytest
from unittest.mock import patch


def test_rss_feeds_is_list_of_dicts():
    from config import RSS_FEEDS
    assert isinstance(RSS_FEEDS, list)
    assert len(RSS_FEEDS) == 11
    for feed in RSS_FEEDS:
        assert "name" in feed
        assert "url" in feed


def test_env_vars_loaded(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-anthropic-key")
    monkeypatch.setenv("NOTION_API_KEY", "test-notion-key")
    monkeypatch.setenv("NOTION_DATABASE_ID", "test-db-id")
    import importlib
    import config
    importlib.reload(config)
    assert config.ANTHROPIC_API_KEY == "test-anthropic-key"
    assert config.NOTION_API_KEY == "test-notion-key"
    assert config.NOTION_DATABASE_ID == "test-db-id"


def test_missing_env_var_raises(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("NOTION_API_KEY", raising=False)
    monkeypatch.delenv("NOTION_DATABASE_ID", raising=False)
    import importlib
    import config
    with pytest.raises(ValueError, match="ANTHROPIC_API_KEY"):
        importlib.reload(config)
