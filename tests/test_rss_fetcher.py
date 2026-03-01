import pytest
from unittest.mock import patch, MagicMock


def _make_mock_feed(entries):
    """Helper to build a feedparser-shaped mock result."""
    mock_feed = MagicMock()
    mock_feed.bozo = False  # bozo=True means feedparser hit a parse error
    mock_feed.entries = entries
    return mock_feed


def _make_mock_entry(title, link, summary, published):
    entry = MagicMock()
    entry.title = title
    entry.link = link
    entry.get = lambda key, default="": {
        "summary": summary,
        "published": published,
    }.get(key, default)
    return entry


def test_fetch_articles_returns_list():
    from rss_fetcher import fetch_all_articles
    feeds = [{"name": "Test Feed", "url": "http://example.com/feed"}]
    entries = [
        _make_mock_entry("Article 1", "http://example.com/1", "Summary 1", "Mon, 01 Mar 2026"),
        _make_mock_entry("Article 2", "http://example.com/2", "Summary 2", "Sun, 28 Feb 2026"),
    ]
    mock_result = _make_mock_feed(entries)
    with patch("rss_fetcher._parse_feed", return_value=mock_result):
        articles = fetch_all_articles(feeds, articles_per_feed=5)
    assert isinstance(articles, list)
    assert len(articles) == 2


def test_fetch_article_has_required_fields():
    from rss_fetcher import fetch_all_articles
    feeds = [{"name": "Test Feed", "url": "http://example.com/feed"}]
    entries = [
        _make_mock_entry("My Title", "http://example.com/1", "My summary", "Mon, 01 Mar 2026"),
    ]
    mock_result = _make_mock_feed(entries)
    with patch("rss_fetcher._parse_feed", return_value=mock_result):
        articles = fetch_all_articles(feeds, articles_per_feed=5)
    article = articles[0]
    assert article["title"] == "My Title"
    assert article["url"] == "http://example.com/1"
    assert article["source"] == "Test Feed"
    assert article["summary"] == "My summary"
    assert article["published"] == "Mon, 01 Mar 2026"


def test_failed_feed_is_skipped_gracefully():
    from rss_fetcher import fetch_all_articles
    feeds = [
        {"name": "Bad Feed", "url": "http://bad.example.com/feed"},
        {"name": "Good Feed", "url": "http://good.example.com/feed"},
    ]
    good_entry = _make_mock_entry("Good Article", "http://good.example.com/1", "Summary", "Mon, 01 Mar 2026")
    good_result = _make_mock_feed([good_entry])

    def fake_parse(url):
        if "bad" in url:
            raise Exception("Connection timeout")
        return good_result

    with patch("rss_fetcher._parse_feed", side_effect=fake_parse):
        articles = fetch_all_articles(feeds, articles_per_feed=5)

    # Should have articles from the good feed only — bad feed didn't crash the run
    assert len(articles) == 1
    assert articles[0]["source"] == "Good Feed"


def test_respects_articles_per_feed_limit():
    from rss_fetcher import fetch_all_articles
    feeds = [{"name": "Test Feed", "url": "http://example.com/feed"}]
    entries = [
        _make_mock_entry(f"Article {i}", f"http://example.com/{i}", f"Summary {i}", "Mon, 01 Mar 2026")
        for i in range(10)
    ]
    mock_result = _make_mock_feed(entries)
    with patch("rss_fetcher._parse_feed", return_value=mock_result):
        articles = fetch_all_articles(feeds, articles_per_feed=3)
    assert len(articles) == 3
