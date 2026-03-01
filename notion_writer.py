# notion_writer.py
# Creates a formatted Notion page for each tool run.
# Each run gets its own page inside the configured Notion database,
# with all 10 ranked articles laid out for quick scanning.

import logging
from datetime import date
from typing import Optional
from notion_client import Client

logger = logging.getLogger(__name__)


def _build_page_title(run_date: date) -> str:
    """Format the page title as: Weekly Digest — Monday, March 3 2026"""
    # %-d removes the leading zero on single-digit days (Linux/macOS only — see note below)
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
    run_date: Optional[date] = None,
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
