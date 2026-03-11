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
        "name": "HubSpot Marketing Blog",
        "url": "https://blog.hubspot.com/marketing/rss.xml",
    },
    {
        "name": "HubSpot Operations Blog",
        "url": "https://blog.hubspot.com/service/rss.xml",
    },
    {
        "name": "Atlassian Blog",
        "url": "https://www.atlassian.com/blog/rss",
    },
    {
        "name": "PMI Blog",
        "url": "https://www.pmi.org/about/press-media/rss-feeds/projectmanagement",
    },
    {
        "name": "MO Pros",
        "url": "https://marketingops.com/feed/",
    },
    {
        "name": "G2 Marketing Solutions",
        "url": "https://learn.g2.com/rss.xml",
    },
    {
        "name": "Agile Sherpas",
        "url": "https://www.agilesherpas.com/blog/rss.xml",
    },
    {
        "name": "MIT Sloan Management Review",
        "url": "https://sloanreview.mit.edu/feed/",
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
    if not (value and value.strip()):
        raise ValueError(
            f"Required environment variable '{key}' is not set. "
            f"Add it to your .env file (local) or GitHub Secrets (CI)."
        )
    return value


ANTHROPIC_API_KEY = _require_env("ANTHROPIC_API_KEY")
NOTION_API_KEY = _require_env("NOTION_API_KEY")
NOTION_DATABASE_ID = _require_env("NOTION_DATABASE_ID")
