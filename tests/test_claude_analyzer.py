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


# ─── _apply_diversity_filter tests ────────────────────────────────────────────

def _make_candidate(rank, source, title="T"):
    return {
        "rank": rank, "source": source, "title": f"{title}{rank}",
        "summary": "", "linkedin_angle": "", "ranking_rationale": "", "hashtags": [],
    }


def test_diversity_filter_caps_source_at_max():
    from claude_analyzer import _apply_diversity_filter
    # 4 from "A", 4 from "B" — max_per_source=2, target=4
    ranked = [_make_candidate(i, "A" if i <= 4 else "B") for i in range(1, 9)]
    result = _apply_diversity_filter(ranked, max_per_source=2, target_count=4)
    assert len(result) == 4
    assert sum(1 for r in result if r["source"] == "A") == 2
    assert sum(1 for r in result if r["source"] == "B") == 2


def test_diversity_filter_renumbers_ranks():
    from claude_analyzer import _apply_diversity_filter
    # Ranks 1,2,3 from "A" but cap is 2 — rank 3 is skipped, rank 4 ("B") becomes rank 3
    ranked = [
        _make_candidate(1, "A"),
        _make_candidate(2, "A"),
        _make_candidate(3, "A"),  # filtered out (3rd from same source)
        _make_candidate(4, "B"),
    ]
    result = _apply_diversity_filter(ranked, max_per_source=2, target_count=4)
    assert [r["rank"] for r in result] == [1, 2, 3]
    assert result[2]["title"] == "T4"  # was rank-4 article, now renumbered to 3


def test_diversity_filter_stops_at_target_count():
    from claude_analyzer import _apply_diversity_filter
    ranked = [_make_candidate(i, f"Source{i}") for i in range(1, 20)]
    result = _apply_diversity_filter(ranked, max_per_source=2, target_count=5)
    assert len(result) == 5


def test_diversity_filter_returns_fewer_when_not_enough_candidates():
    from claude_analyzer import _apply_diversity_filter
    # Only 2 unique sources, each capped at 1 — can't fill target of 5
    ranked = [
        _make_candidate(1, "A"), _make_candidate(2, "A"),
        _make_candidate(3, "B"), _make_candidate(4, "B"),
    ]
    result = _apply_diversity_filter(ranked, max_per_source=1, target_count=5)
    assert len(result) == 2  # only 2 available after cap
