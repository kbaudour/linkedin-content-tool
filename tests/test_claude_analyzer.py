import json
import pytest
from unittest.mock import MagicMock, patch


SAMPLE_ARTICLES = [
    {
        "title": "The Future of Marketing Ops",
        "url": "http://example.com/1",
        "source": "MarTech",
        "published": "Mon, 01 Mar 2026",
        "summary": "How marketing operations teams are adapting to AI.",
    },
    {
        "title": "Salesforce Spring Release 2026",
        "url": "http://example.com/2",
        "source": "Salesforce Blog",
        "published": "Sun, 28 Feb 2026",
        "summary": "New features in the Salesforce Spring 2026 release.",
    },
]

SAMPLE_CLAUDE_RESPONSE = json.dumps([
    {
        "rank": 1,
        "title": "The Future of Marketing Ops",
        "source": "MarTech",
        "summary": "Discusses AI adoption in marketing ops. Key takeaway: practitioners need to upskill now.",
        "linkedin_angle": "Share your own experience replacing manual processes with AI — practitioners trust peers over vendors.",
        "ranking_rationale": "Highly relevant to the audience and aligns directly with the user's practitioner background.",
        "hashtags": ["#MarketingOps", "#MarTech", "#AI", "#B2BMarketing"],
    },
])


def test_analyze_returns_list_of_dicts():
    from claude_analyzer import analyze_articles
    mock_client = MagicMock()
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text=SAMPLE_CLAUDE_RESPONSE)]
    mock_client.messages.create.return_value = mock_message

    with patch("claude_analyzer.anthropic.Anthropic", return_value=mock_client):
        results = analyze_articles(SAMPLE_ARTICLES, api_key="fake-key")

    assert isinstance(results, list)
    assert len(results) == 1


def test_analyze_result_has_required_fields():
    from claude_analyzer import analyze_articles
    mock_client = MagicMock()
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text=SAMPLE_CLAUDE_RESPONSE)]
    mock_client.messages.create.return_value = mock_message

    with patch("claude_analyzer.anthropic.Anthropic", return_value=mock_client):
        results = analyze_articles(SAMPLE_ARTICLES, api_key="fake-key")

    article = results[0]
    for field in ["rank", "title", "source", "summary", "linkedin_angle", "ranking_rationale", "hashtags"]:
        assert field in article, f"Missing field: {field}"


def test_analyze_handles_json_wrapped_in_markdown():
    """Claude sometimes wraps JSON in ```json ... ``` fences. We must strip them."""
    from claude_analyzer import analyze_articles
    wrapped = f"```json\n{SAMPLE_CLAUDE_RESPONSE}\n```"
    mock_client = MagicMock()
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text=wrapped)]
    mock_client.messages.create.return_value = mock_message

    with patch("claude_analyzer.anthropic.Anthropic", return_value=mock_client):
        results = analyze_articles(SAMPLE_ARTICLES, api_key="fake-key")

    assert isinstance(results, list)
    assert len(results) == 1


def test_analyze_raises_on_invalid_json():
    from claude_analyzer import analyze_articles
    mock_client = MagicMock()
    mock_message = MagicMock()
    mock_message.content = [MagicMock(text="This is not JSON at all.")]
    mock_client.messages.create.return_value = mock_message

    with patch("claude_analyzer.anthropic.Anthropic", return_value=mock_client):
        with pytest.raises(ValueError, match="Claude returned unparseable JSON"):
            analyze_articles(SAMPLE_ARTICLES, api_key="fake-key")


def test_analyze_raises_on_empty_articles():
    from claude_analyzer import analyze_articles
    with pytest.raises(ValueError, match="requires at least one article"):
        analyze_articles([], api_key="fake-key")
