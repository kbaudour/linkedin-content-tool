# LinkedIn Content Intelligence Tool — Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a Python automation tool that fetches RSS articles, scores them with Claude API, and writes a ranked digest to Notion, running on a GitHub Actions schedule.

**Architecture:** Seven independent modules — config loads env vars, rss_fetcher pulls articles from 9 feeds, claude_analyzer sends all articles to Claude in one structured prompt and gets back JSON, notion_writer creates a formatted page in a Notion database. main.py orchestrates them in sequence. GitHub Actions runs the whole thing on a cron schedule.

**Tech Stack:** Python 3.11+, feedparser, anthropic SDK, notion-client, python-dotenv, pytest (tests), GitHub Actions (scheduling)

---

## Task 1: Project scaffolding — .gitignore, requirements.txt, .env template

**Files:**
- Create: `.gitignore`
- Create: `requirements.txt`
- Create: `.env` (template only — no real keys)

**Step 1: Create .gitignore**

```
.env
__pycache__/
*.pyc
.DS_Store
venv/
.venv/
*.egg-info/
dist/
.pytest_cache/
```

Save to `.gitignore`.

**Step 2: Create requirements.txt**

```
feedparser==6.0.11
anthropic>=0.40.0
notion-client>=2.2.1
python-dotenv>=1.0.0
pytest>=8.0.0
pytest-mock>=3.14.0
```

**Step 3: Verify .env exists and has the right shape**

The `.env` file already exists (user opened it in IDE). Confirm it has these keys (values can be empty for now):

```
ANTHROPIC_API_KEY=
NOTION_API_KEY=
NOTION_DATABASE_ID=
```

**Step 4: Install dependencies**

```bash
pip install -r requirements.txt
```

Expected: all packages install without errors.

**Step 5: Commit**

```bash
git init  # if not already a git repo
git add .gitignore requirements.txt
git commit -m "chore: project scaffolding — .gitignore and requirements"
```

---

## Task 2: config.py — RSS feeds and env loading

**Files:**
- Create: `config.py`
- Create: `tests/test_config.py`

**Step 1: Write the failing test**

```python
# tests/test_config.py
import os
import pytest
from unittest.mock import patch


def test_rss_feeds_is_list_of_dicts():
    from config import RSS_FEEDS
    assert isinstance(RSS_FEEDS, list)
    assert len(RSS_FEEDS) == 9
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
```

**Step 2: Run test to verify it fails**

```bash
pytest tests/test_config.py -v
```

Expected: `ModuleNotFoundError: No module named 'config'`

**Step 3: Write config.py**

```python
# config.py
# Central configuration — RSS feed definitions and environment variable loading.
# All sensitive values are read from .env — never hardcode keys here.

import os
from dotenv import load_dotenv

# Load .env file into environment (no-op if already set, safe for GitHub Actions)
load_dotenv()

# ─── RSS FEEDS ─────────────────────────────────────────────────────────────────
# Each entry has a human-readable "name" (used in Notion output) and "url".
# Verify these URLs periodically — RSS feeds sometimes move without notice.
RSS_FEEDS = [
    {
        "name": "MarTech",
        "url": "https://martech.org/feed/",
    },
    {
        "name": "Chiefmartec",
        "url": "https://chiefmartec.com/feed/",
    },
    {
        "name": "Heinz Marketing",
        "url": "https://www.heinzmarketing.com/feed/",
    },
    {
        "name": "Demand Gen Report",
        "url": "https://www.demandgenreport.com/feed/",
    },
    {
        "name": "Salesforce Blog",
        "url": "https://www.salesforce.com/blog/feed/",
    },
    {
        "name": "Adobe Marketo Blog",
        "url": "https://business.adobe.com/blog/rss",
    },
    {
        "name": "HubSpot Operations Blog",
        "url": "https://blog.hubspot.com/marketing/rss.xml",
    },
    {
        "name": "Atlassian Blog",
        "url": "https://www.atlassian.com/blog/rss",
    },
    {
        "name": "PMI Blog",
        "url": "https://www.pmi.org/about/press-media/rss-feeds/projectmanagement",
    },
]

# How many recent articles to fetch per feed
ARTICLES_PER_FEED = 5

# How many top articles Claude should return
TOP_N_ARTICLES = 10

# ─── ENVIRONMENT VARIABLES ─────────────────────────────────────────────────────
# These are loaded from .env locally and from GitHub Secrets in CI.
# We fail loudly here if any required key is missing — better to crash at startup
# than to fail silently deep inside the run.

def _require_env(key: str) -> str:
    value = os.getenv(key)
    if not value:
        raise ValueError(
            f"Required environment variable '{key}' is not set. "
            f"Add it to your .env file (local) or GitHub Secrets (CI)."
        )
    return value


ANTHROPIC_API_KEY = _require_env("ANTHROPIC_API_KEY")
NOTION_API_KEY = _require_env("NOTION_API_KEY")
NOTION_DATABASE_ID = _require_env("NOTION_DATABASE_ID")
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_config.py -v
```

Expected: 3 tests PASS. (The `test_missing_env_var_raises` test requires unsetting all three — pytest monkeypatch handles this.)

**Step 5: Commit**

```bash
git add config.py tests/test_config.py
git commit -m "feat: config — RSS feeds and env var loading with validation"
```

---

## Task 3: rss_fetcher.py — Fetch articles from all feeds

**Files:**
- Create: `rss_fetcher.py`
- Create: `tests/test_rss_fetcher.py`

**Step 1: Write the failing tests**

```python
# tests/test_rss_fetcher.py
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
    with patch("feedparser.parse", return_value=mock_result):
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
    with patch("feedparser.parse", return_value=mock_result):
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

    with patch("feedparser.parse", side_effect=fake_parse):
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
    with patch("feedparser.parse", return_value=mock_result):
        articles = fetch_all_articles(feeds, articles_per_feed=3)
    assert len(articles) == 3
```

**Step 2: Run tests to verify they fail**

```bash
pytest tests/test_rss_fetcher.py -v
```

Expected: `ModuleNotFoundError: No module named 'rss_fetcher'`

**Step 3: Write rss_fetcher.py**

```python
# rss_fetcher.py
# Fetches recent articles from a list of RSS feeds.
# Each feed is processed independently — a failure on one feed
# logs a warning and continues rather than crashing the whole run.

import logging
import feedparser

logger = logging.getLogger(__name__)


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
            parsed = feedparser.parse(url)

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

            logger.info(f"  → {len(entries)} articles fetched from {name}")

        except Exception as e:
            # Log the failure with full traceback context but keep going.
            logger.error(f"Failed to fetch feed '{name}' ({url}): {e}")
            continue

    return all_articles
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_rss_fetcher.py -v
```

Expected: 4 tests PASS.

**Step 5: Commit**

```bash
git add rss_fetcher.py tests/test_rss_fetcher.py
git commit -m "feat: rss_fetcher — fetch articles from multiple feeds with graceful error handling"
```

---

## Task 4: claude_analyzer.py — Score and rank articles with Claude

**Files:**
- Create: `claude_analyzer.py`
- Create: `tests/test_claude_analyzer.py`

**Step 1: Write the failing tests**

```python
# tests/test_claude_analyzer.py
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
```

**Step 2: Run tests to verify they fail**

```bash
pytest tests/test_claude_analyzer.py -v
```

Expected: `ModuleNotFoundError: No module named 'claude_analyzer'`

**Step 3: Write claude_analyzer.py**

```python
# claude_analyzer.py
# Sends all fetched articles to Claude and gets back a ranked top-10 list.
# The PROMPT constant below is intentionally easy to find and edit —
# tweak the criteria weights or persona description here as needed.

import json
import re
import logging
import anthropic

logger = logging.getLogger(__name__)

# ─── CLAUDE MODEL ──────────────────────────────────────────────────────────────
CLAUDE_MODEL = "claude-opus-4-6"

# ─── PROMPT ────────────────────────────────────────────────────────────────────
# Edit this block to change how Claude scores and ranks articles.
# The {articles_block} placeholder is filled in at runtime with the fetched articles.

SYSTEM_PROMPT = """You are a content strategist helping a senior B2B marketing leader identify the best articles to inspire LinkedIn posts.

The user's profile:
- PMP-certified Senior Marketing Technology Leader
- 8+ years hands-on experience in MarTech, Marketing Operations, Salesforce, Marketo, Dynamics 365
- Deep expertise in ABM, lead scoring, revenue operations, and SDLC design
- Target LinkedIn audience: Marketing Ops professionals, MarTech practitioners, and B2B marketing leaders
- Goal: Find articles that can inspire authentic, credible LinkedIn posts written in the user's own voice

Your scoring criteria (in priority order — weight them accordingly):
1. Relevance to audience — Is this genuinely useful to MarTech and Marketing Ops practitioners on LinkedIn? (highest weight)
2. Credibility fit — Can the user speak to this authentically given their practitioner background?
3. Actionability — Can the audience do something concrete with this insight?
4. Novelty — Fresh perspective, new tool, or emerging trend rather than well-worn topic?
5. Timeliness — Tied to a current event or news cycle? (lowest weight — evergreen content is preferred)

You must return a JSON array of the top 10 articles, ranked 1 (best) through 10. Return ONLY the JSON array — no markdown fences, no preamble, no explanation.

Each object in the array must have exactly these fields:
- "rank": integer 1-10
- "title": string — exact article title
- "source": string — publication name
- "summary": string — 2-3 sentences covering the key points
- "linkedin_angle": string — the specific hook or angle the user could build a post around
- "ranking_rationale": string — one sentence explaining why this article ranked where it did
- "hashtags": array of 3-5 strings, each starting with #
"""

USER_PROMPT_TEMPLATE = """Here are the articles to score and rank:

{articles_block}

Return the top 10 as a JSON array. Rank 1 is the best article for inspiring a LinkedIn post given the criteria above."""


def _format_articles_for_prompt(articles: list[dict]) -> str:
    """Render the article list into a readable block for the prompt."""
    lines = []
    for i, article in enumerate(articles, 1):
        lines.append(f"--- Article {i} ---")
        lines.append(f"Title: {article['title']}")
        lines.append(f"Source: {article['source']}")
        lines.append(f"Published: {article['published']}")
        lines.append(f"URL: {article['url']}")
        lines.append(f"Summary: {article['summary']}")
        lines.append("")
    return "\n".join(lines)


def _strip_json_fences(text: str) -> str:
    """Remove ```json ... ``` or ``` ... ``` wrappers that Claude sometimes adds."""
    cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip())
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return cleaned.strip()


def analyze_articles(articles: list[dict], api_key: str) -> list[dict]:
    """
    Send all articles to Claude and return the ranked top-10 list.

    Args:
        articles: List of article dicts from rss_fetcher.fetch_all_articles().
        api_key: Anthropic API key.

    Returns:
        List of ranked article dicts as returned by Claude.

    Raises:
        ValueError: If Claude's response can't be parsed as JSON.
    """
    client = anthropic.Anthropic(api_key=api_key)

    articles_block = _format_articles_for_prompt(articles)
    user_message = USER_PROMPT_TEMPLATE.format(articles_block=articles_block)

    logger.info(f"Sending {len(articles)} articles to Claude ({CLAUDE_MODEL}) for ranking...")

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=4096,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    raw_text = message.content[0].text
    logger.info("Claude response received.")

    # Strip any accidental markdown fences before parsing
    cleaned = _strip_json_fences(raw_text)

    try:
        ranked = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise ValueError(
            f"Claude returned unparseable JSON. Parse error: {e}\n\nRaw response:\n{raw_text}"
        )

    logger.info(f"Successfully ranked {len(ranked)} articles.")
    return ranked
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_claude_analyzer.py -v
```

Expected: 4 tests PASS.

**Step 5: Commit**

```bash
git add claude_analyzer.py tests/test_claude_analyzer.py
git commit -m "feat: claude_analyzer — rank articles via Claude with structured JSON output"
```

---

## Task 5: notion_writer.py — Write ranked digest to Notion

**Files:**
- Create: `notion_writer.py`
- Create: `tests/test_notion_writer.py`

**Step 1: Write the failing tests**

```python
# tests/test_notion_writer.py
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
```

**Step 2: Run tests to verify they fail**

```bash
pytest tests/test_notion_writer.py -v
```

Expected: `ModuleNotFoundError: No module named 'notion_writer'`

**Step 3: Write notion_writer.py**

```python
# notion_writer.py
# Creates a formatted Notion page for each tool run.
# Each run gets its own page inside the configured Notion database,
# with all 10 ranked articles laid out for quick scanning.

import logging
from datetime import date
from notion_client import Client

logger = logging.getLogger(__name__)


def _build_page_title(run_date: date) -> str:
    """Format the page title as: Weekly Digest — Monday, March 3 2026"""
    # %-d removes the leading zero on single-digit days (platform-specific on Windows — fine for Linux/macOS/CI)
    return run_date.strftime("Weekly Digest — %A, %B %-d %Y")


def _text(content: str) -> dict:
    """Shorthand for a plain Notion rich_text object."""
    return {"type": "text", "text": {"content": content}}


def _heading(level: int, content: str) -> dict:
    """Create a Notion heading block (level 1, 2, or 3)."""
    heading_type = f"heading_{level}"
    return {
        "object": "block",
        "type": heading_type,
        heading_type: {
            "rich_text": [_text(content)],
        },
    }


def _paragraph(content: str) -> dict:
    """Create a Notion paragraph block."""
    return {
        "object": "block",
        "type": "paragraph",
        "paragraph": {
            "rich_text": [_text(content)],
        },
    }


def _divider() -> dict:
    """Create a Notion divider block."""
    return {"object": "block", "type": "divider", "divider": {}}


def _build_article_blocks(article: dict) -> list[dict]:
    """
    Turn a single ranked article dict into a list of Notion content blocks.
    Each article gets a heading, then labeled paragraphs for each field.
    """
    rank = article.get("rank", "?")
    title = article.get("title", "Untitled")
    source = article.get("source", "Unknown source")
    summary = article.get("summary", "")
    angle = article.get("linkedin_angle", "")
    rationale = article.get("ranking_rationale", "")
    hashtags = article.get("hashtags", [])
    hashtag_str = "  ".join(hashtags) if hashtags else ""

    return [
        _heading(2, f"#{rank} — {title}"),
        _paragraph(f"📰 Source: {source}"),
        _paragraph(f"📝 Summary: {summary}"),
        _paragraph(f"💡 LinkedIn Angle: {angle}"),
        _paragraph(f"🎯 Why This Ranked Here: {rationale}"),
        _paragraph(f"🏷️ Hashtags: {hashtag_str}"),
        _divider(),
    ]


def create_digest_page(
    ranked_articles: list[dict],
    api_key: str,
    database_id: str,
    run_date: date | None = None,
) -> str:
    """
    Create a new Notion page in the target database with all ranked articles.

    Args:
        ranked_articles: Ordered list of article dicts from claude_analyzer.
        api_key: Notion integration token.
        database_id: ID of the Notion database to create the page in.
        run_date: The date to use in the page title (defaults to today).

    Returns:
        URL of the newly created Notion page.
    """
    if run_date is None:
        run_date = date.today()

    client = Client(auth=api_key)
    page_title = _build_page_title(run_date)

    logger.info(f"Creating Notion page: '{page_title}'")

    # Build all content blocks — intro header + one section per article
    blocks = [
        _heading(1, page_title),
        _paragraph(
            f"Top {len(ranked_articles)} articles ranked by relevance to your LinkedIn audience. "
            "Pick one and write a post today."
        ),
        _divider(),
    ]

    for article in ranked_articles:
        blocks.extend(_build_article_blocks(article))

    # Notion's API has a 100-block limit per request.
    # Each article generates 7 blocks; 10 articles = 70 blocks + 3 intro = 73 — safely under the limit.
    response = client.pages.create(
        parent={"database_id": database_id},
        properties={
            "title": {
                "title": [_text(page_title)],
            }
        },
        children=blocks,
    )

    page_url = response.get("url", "URL not returned by Notion API")
    logger.info(f"Notion page created: {page_url}")
    return page_url
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_notion_writer.py -v
```

Expected: 4 tests PASS.

**Step 5: Commit**

```bash
git add notion_writer.py tests/test_notion_writer.py
git commit -m "feat: notion_writer — create formatted digest page in Notion database"
```

---

## Task 6: main.py — Orchestration entry point

**Files:**
- Create: `main.py`
- Create: `tests/test_main.py`

**Step 1: Write the failing tests**

```python
# tests/test_main.py
import pytest
from unittest.mock import patch, MagicMock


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
        mock_config.TOP_N_ARTICLES = 10
        mock_config.ANTHROPIC_API_KEY = "fake-anthropic"
        mock_config.NOTION_API_KEY = "fake-notion"
        mock_config.NOTION_DATABASE_ID = "fake-db"

        with caplog.at_level(logging.INFO):
            from main import run
            run()

    mock_fetch.assert_called_once()
    mock_analyze.assert_called_once()
    mock_write.assert_called_once()


def test_main_exits_gracefully_on_fetch_failure():
    """If fetching returns zero articles, raise SystemExit with a clear message."""
    with patch("main.fetch_all_articles", return_value=[]), \
         patch("main.config") as mock_config:

        mock_config.RSS_FEEDS = []
        mock_config.ARTICLES_PER_FEED = 5
        mock_config.TOP_N_ARTICLES = 10
        mock_config.ANTHROPIC_API_KEY = "fake"
        mock_config.NOTION_API_KEY = "fake"
        mock_config.NOTION_DATABASE_ID = "fake"

        from main import run
        with pytest.raises(SystemExit):
            run()
```

**Step 2: Run tests to verify they fail**

```bash
pytest tests/test_main.py -v
```

Expected: `ModuleNotFoundError: No module named 'main'`

**Step 3: Write main.py**

```python
# main.py
# Entry point — runs the full pipeline: fetch → analyze → write to Notion.
# Run locally with: python main.py
# Runs automatically via GitHub Actions on Monday and Thursday at 8am UTC.

import logging
import sys

import config
from rss_fetcher import fetch_all_articles
from claude_analyzer import analyze_articles
from notion_writer import create_digest_page

# ─── LOGGING ───────────────────────────────────────────────────────────────────
# Structured logs make it easy to follow the run in GitHub Actions output.
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


def run():
    """Execute the full pipeline. Raises SystemExit on unrecoverable errors."""

    # ── Step 1: Fetch articles ─────────────────────────────────────────────────
    logger.info("=== Step 1: Fetching RSS articles ===")
    articles = fetch_all_articles(config.RSS_FEEDS, articles_per_feed=config.ARTICLES_PER_FEED)

    if not articles:
        logger.error("No articles were fetched. All feeds may have failed. Exiting.")
        sys.exit(1)

    logger.info(f"Total articles fetched: {len(articles)}")

    # ── Step 2: Rank with Claude ───────────────────────────────────────────────
    logger.info("=== Step 2: Ranking articles with Claude ===")
    try:
        ranked = analyze_articles(articles, api_key=config.ANTHROPIC_API_KEY)
    except Exception as e:
        logger.error(f"Claude analysis failed: {e}")
        sys.exit(1)

    logger.info(f"Claude returned {len(ranked)} ranked articles.")

    # ── Step 3: Write to Notion ────────────────────────────────────────────────
    logger.info("=== Step 3: Writing digest to Notion ===")
    try:
        page_url = create_digest_page(
            ranked_articles=ranked,
            api_key=config.NOTION_API_KEY,
            database_id=config.NOTION_DATABASE_ID,
        )
    except Exception as e:
        logger.error(f"Notion write failed: {e}")
        sys.exit(1)

    logger.info("=== Run complete ===")
    logger.info(f"Notion digest page: {page_url}")


if __name__ == "__main__":
    run()
```

**Step 4: Run tests to verify they pass**

```bash
pytest tests/test_main.py -v
```

Expected: 2 tests PASS.

**Step 5: Run the full test suite**

```bash
pytest tests/ -v
```

Expected: All tests PASS.

**Step 6: Commit**

```bash
git add main.py tests/test_main.py
git commit -m "feat: main — orchestration entry point with step logging and error handling"
```

---

## Task 7: GitHub Actions workflow

**Files:**
- Create: `.github/workflows/run.yml`

**Step 1: Create the workflow file**

No test needed — YAML is validated by GitHub on push.

```yaml
# .github/workflows/run.yml
# Runs the LinkedIn content digest pipeline on a schedule and on demand.
# Requires three repository secrets: ANTHROPIC_API_KEY, NOTION_API_KEY, NOTION_DATABASE_ID.
# See README.md for instructions on adding secrets to your repository.

name: LinkedIn Content Digest

on:
  # Run every Monday and Thursday at 8am UTC
  schedule:
    - cron: "0 8 * * 1,4"

  # Allow manual triggering from the GitHub Actions tab
  workflow_dispatch:

jobs:
  run-digest:
    runs-on: ubuntu-latest

    steps:
      - name: Check out repository
        uses: actions/checkout@v4

      - name: Set up Python 3.11
        uses: actions/setup-python@v5
        with:
          python-version: "3.11"

      - name: Cache pip dependencies
        uses: actions/cache@v4
        with:
          path: ~/.cache/pip
          key: ${{ runner.os }}-pip-${{ hashFiles('requirements.txt') }}
          restore-keys: |
            ${{ runner.os }}-pip-

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run digest pipeline
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
          NOTION_API_KEY: ${{ secrets.NOTION_API_KEY }}
          NOTION_DATABASE_ID: ${{ secrets.NOTION_DATABASE_ID }}
        run: python main.py
```

**Step 2: Commit**

```bash
mkdir -p .github/workflows
git add .github/workflows/run.yml
git commit -m "ci: GitHub Actions workflow — scheduled Monday/Thursday + manual trigger"
```

---

## Task 8: README.md

**Files:**
- Create: `README.md`

**Step 1: Write README.md**

```markdown
# LinkedIn Content Intelligence Tool

Automatically fetches recent articles from 9 MarTech and B2B marketing RSS feeds, scores and ranks them using Claude, and writes a clean digest to Notion — ready for you to pick an article and write a LinkedIn post.

Runs on a schedule (Monday and Thursday at 8am UTC) via GitHub Actions, or on demand from the Actions tab.

---

## What It Does

1. **Fetches** the 5 most recent articles from each of 9 RSS feeds (MarTech, Chiefmartec, Heinz Marketing, Demand Gen Report, Salesforce Blog, Adobe Marketo Blog, HubSpot Operations Blog, Atlassian Blog, PMI Blog)
2. **Scores and ranks** all articles using Claude against five criteria: audience relevance, credibility fit, actionability, novelty, and timeliness
3. **Writes** a formatted Notion page with the top 10 ranked articles, each with a summary, suggested LinkedIn angle, and hashtags

---

## Prerequisites

- Python 3.11+
- An [Anthropic API key](https://console.anthropic.com/)
- A [Notion integration token](https://www.notion.so/my-integrations)
- A Notion database ID (see below)

---

## Local Setup

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd linkedin-content-tool
```

### 2. Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Create your .env file

```bash
cp .env.example .env   # or create .env manually
```

Edit `.env` and fill in your keys:

```
ANTHROPIC_API_KEY=sk-ant-...
NOTION_API_KEY=secret_...
NOTION_DATABASE_ID=your-database-id-here
```

### 5. Run

```bash
python main.py
```

---

## How to Get Your Notion Database ID

Your Notion Database ID is the 32-character string in the URL when you open your database in Notion.

**Example URL:**
```
https://www.notion.so/myworkspace/abc123def456...?v=...
                                  ^^^^^^^^^^^^^^^^
                                  This is your database ID (32 hex chars)
```

**Steps:**
1. Open your Notion database in a browser (not the desktop app)
2. Copy the URL from the address bar
3. The database ID is the segment after the last `/` and before the `?`
4. It looks like: `abc123def456abc123def456abc12345`

**Also:** Make sure your Notion integration has access to the database. Open the database in Notion → click the `...` menu → `Connections` → add your integration.

---

## How to Get a Notion API Key

1. Go to [https://www.notion.so/my-integrations](https://www.notion.so/my-integrations)
2. Click **+ New integration**
3. Give it a name (e.g., "LinkedIn Content Tool"), select your workspace
4. Under **Capabilities**, enable: Read content, Update content, Insert content
5. Click **Submit** → copy the **Internal Integration Token** (starts with `secret_`)

---

## Adding API Keys as GitHub Secrets

GitHub Actions reads your API keys from repository secrets — they are never stored in code.

1. Go to your repository on GitHub
2. Click **Settings** → **Secrets and variables** → **Actions**
3. Click **New repository secret** and add each of the following:
   - `ANTHROPIC_API_KEY` — your Anthropic key
   - `NOTION_API_KEY` — your Notion integration token
   - `NOTION_DATABASE_ID` — your database ID

---

## How the Schedule Works

The workflow runs automatically at **8am UTC every Monday and Thursday** (cron: `0 8 * * 1,4`).

**To trigger a manual run:**
1. Go to your repository on GitHub
2. Click the **Actions** tab
3. Click **LinkedIn Content Digest** in the left sidebar
4. Click **Run workflow** → **Run workflow**

The run typically takes 60–90 seconds. When it completes, a new page will appear in your Notion database.

---

## Adjusting the Claude Prompt

The scoring criteria and persona description are in `claude_analyzer.py` — look for the `SYSTEM_PROMPT` and `USER_PROMPT_TEMPLATE` constants near the top of the file. Edit those strings to change how Claude evaluates articles.
```

**Step 2: Commit**

```bash
git add README.md
git commit -m "docs: README with setup, Notion instructions, and GitHub Actions guide"
```

---

## Task 9: Final verification — run full test suite and smoke test

**Step 1: Run the complete test suite**

```bash
pytest tests/ -v --tb=short
```

Expected: All tests PASS. Count should be 13+ tests across 5 test files.

**Step 2: Verify the tool can import cleanly (env keys set)**

```bash
python -c "import config; print('config OK')"
```

Expected: `config OK` (requires .env to have valid keys set, even dummy values)

**Step 3: Final commit if any cleanup was needed**

```bash
git add -A
git status  # confirm nothing unexpected
git commit -m "chore: final cleanup and verification"
```

---

## Post-Build Checklist

After all tasks are complete:
- [ ] All 13+ pytest tests pass
- [ ] `.env` has real API keys filled in
- [ ] Notion integration has been connected to the target database in Notion UI
- [ ] GitHub Secrets added: `ANTHROPIC_API_KEY`, `NOTION_API_KEY`, `NOTION_DATABASE_ID`
- [ ] Pushed to GitHub — Actions tab shows the workflow is present
- [ ] Manual workflow trigger from GitHub Actions tab completes successfully
- [ ] Notion database shows a new digest page after the run
