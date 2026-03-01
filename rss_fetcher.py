# rss_fetcher.py
# Fetches recent articles from a list of RSS feeds.
# Each feed is processed independently — a failure on one feed
# logs a warning and continues rather than crashing the whole run.

import logging
import requests
import feedparser

logger = logging.getLogger(__name__)

# Timeout in seconds for each individual feed request.
# Prevents a slow or hanging feed from blocking the entire run.
FEED_TIMEOUT = 10

# Send a browser-like User-Agent so feeds that block bots return 200 instead of 403.
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}


def _parse_feed(url: str) -> feedparser.FeedParserDict:
    """Fetch and parse a single feed URL with a timeout and browser User-Agent."""
    response = requests.get(url, headers=_HEADERS, timeout=FEED_TIMEOUT)
    response.raise_for_status()
    return feedparser.parse(response.content)


def fetch_all_articles(feeds: list[dict], articles_per_feed: int = 5) -> list[dict]:
    """
    Fetch the most recent articles from each feed in the feeds list.

    Args:
        feeds: List of dicts with "name" and "url" keys (from config.RSS_FEEDS).
        articles_per_feed: Max articles to pull from each feed.

    Returns:
        Flat list of article dicts, each with: title, url, source, published, summary.
    """
    all_articles = []

    for feed_config in feeds:
        name = feed_config["name"]
        url = feed_config["url"]

        try:
            logger.info(f"Fetching feed: {name} ({url})")
            parsed = _parse_feed(url)

            # feedparser sets bozo=True when the feed is malformed but still parseable.
            # We log it as a warning but continue processing whatever entries we got.
            if parsed.bozo:
                logger.warning(f"Feed '{name}' returned a malformed/partial response — proceeding anyway.")

            entries = parsed.entries[:articles_per_feed]

            for entry in entries:
                article = {
                    "title": getattr(entry, "title", "Untitled"),
                    "url": getattr(entry, "link", ""),
                    "source": name,
                    "published": entry.get("published", "Unknown date"),
                    # Some feeds use "summary", others use "description" — try both.
                    "summary": entry.get("summary", entry.get("description", "No summary available.")),
                }
                all_articles.append(article)

            logger.info(f"  -> {len(entries)} articles fetched from {name}")

        except Exception as e:
            # Log the failure with full traceback context but keep going.
            logger.error(f"Failed to fetch feed '{name}' ({url}): {e}", exc_info=True)
            continue

    return all_articles
