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
        ranked = analyze_articles(
            articles,
            api_key=config.ANTHROPIC_API_KEY,
            notion_api_key=config.NOTION_API_KEY,
            notion_database_id=config.NOTION_DATABASE_ID,
        )
    except Exception as e:
        logger.error(f"Claude analysis failed: {e}", exc_info=True)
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
        logger.error(f"Notion write failed: {e}", exc_info=True)
        sys.exit(1)

    logger.info("=== Run complete ===")
    logger.info(f"Notion digest page: {page_url}")


if __name__ == "__main__":
    run()
