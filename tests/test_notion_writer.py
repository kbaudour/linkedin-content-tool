import pytest
from unittest.mock import MagicMock, patch
from datetime import date


SAMPLE_RANKED = [
    {
        "rank": 1,
        "title": "The Future of Marketing Ops",
        "source": "MarTech",
        "summary": "Key insights on AI adoption in marketing operations.",
        "linkedin_angle": "Share your own AI journey — practitioners trust peers.",
        "ranking_rationale": "Highly relevant to the target audience.",
        "hashtags": ["#MarketingOps", "#MarTech", "#AI"],
    },
    {
        "rank": 2,
        "title": "Salesforce Spring 2026 Features",
        "source": "Salesforce Blog",
        "summary": "New automation tools in the Spring release.",
        "linkedin_angle": "Which of these features will actually save your team time?",
        "ranking_rationale": "Directly actionable for Salesforce admins.",
        "hashtags": ["#Salesforce", "#CRM", "#MarTech"],
    },
]


def test_create_digest_page_calls_notion_api():
    from notion_writer import create_digest_page
    mock_client = MagicMock()
    mock_client.pages.create.return_value = {"id": "page-123", "url": "https://notion.so/page-123"}

    with patch("notion_writer.Client", return_value=mock_client):
        url = create_digest_page(
            ranked_articles=SAMPLE_RANKED,
            api_key="fake-notion-key",
            database_id="fake-db-id",
            run_date=date(2026, 3, 2),
        )

    mock_client.pages.create.assert_called_once()
    assert url == "https://notion.so/page-123"


def test_create_digest_page_returns_url():
    from notion_writer import create_digest_page
    mock_client = MagicMock()
    mock_client.pages.create.return_value = {
        "id": "abc123",
        "url": "https://notion.so/test-page",
    }

    with patch("notion_writer.Client", return_value=mock_client):
        result = create_digest_page(
            ranked_articles=SAMPLE_RANKED,
            api_key="fake",
            database_id="fake-db",
            run_date=date(2026, 3, 2),
        )

    assert result == "https://notion.so/test-page"


def test_page_title_uses_run_date():
    from notion_writer import _build_page_title
    title = _build_page_title(date(2026, 3, 2))
    assert title == "Weekly Digest — Monday, March 2 2026"


def test_page_title_formats_day_without_leading_zero():
    from notion_writer import _build_page_title
    title = _build_page_title(date(2026, 3, 9))
    assert title == "Weekly Digest — Monday, March 9 2026"
