# tests/test_main.py
import pytest
from unittest.mock import patch

import os
os.environ.setdefault("ANTHROPIC_API_KEY", "fake-for-testing")
os.environ.setdefault("NOTION_API_KEY", "fake-for-testing")
os.environ.setdefault("NOTION_DATABASE_ID", "fake-for-testing")


def test_main_happy_path_logs_success(caplog):
    """Full happy path: fetch → analyze → write → log success URL."""
    import logging
    mock_articles = [{"title": "Test", "url": "http://example.com", "source": "Test", "published": "today", "summary": "summary"}]
    mock_ranked = [{"rank": 1, "title": "Test", "source": "Test", "summary": "s", "linkedin_angle": "a", "ranking_rationale": "r", "hashtags": ["#A"]}]
    mock_url = "https://notion.so/new-page"

    with patch("main.fetch_all_articles", return_value=mock_articles) as mock_fetch, \
         patch("main.analyze_articles", return_value=mock_ranked) as mock_analyze, \
         patch("main.create_digest_page", return_value=mock_url) as mock_write, \
         patch("main.config") as mock_config:

        mock_config.RSS_FEEDS = [{"name": "Test", "url": "http://example.com/feed"}]
        mock_config.ARTICLES_PER_FEED = 5
        mock_config.ANTHROPIC_API_KEY = "fake-anthropic"
        mock_config.NOTION_API_KEY = "fake-notion"
        mock_config.NOTION_DATABASE_ID = "fake-db"

        with caplog.at_level(logging.INFO):
            from main import run
            run()

        assert "https://notion.so/new-page" in caplog.text
        assert "Run complete" in caplog.text

    mock_fetch.assert_called_once()
    mock_analyze.assert_called_once()
    mock_write.assert_called_once()


def test_main_exits_gracefully_on_fetch_failure():
    """If fetching returns zero articles, raise SystemExit with a clear message."""
    with patch("main.fetch_all_articles", return_value=[]), \
         patch("main.config") as mock_config:

        mock_config.RSS_FEEDS = []
        mock_config.ARTICLES_PER_FEED = 5
        mock_config.ANTHROPIC_API_KEY = "fake"
        mock_config.NOTION_API_KEY = "fake"
        mock_config.NOTION_DATABASE_ID = "fake"

        from main import run
        with pytest.raises(SystemExit) as exc_info:
            run()
        assert exc_info.value.code == 1
