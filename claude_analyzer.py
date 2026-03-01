# claude_analyzer.py
# Sends all fetched articles to Claude and gets back a ranked top-10 list.
# The PROMPT constants below are intentionally easy to find and edit —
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
    if not articles:
        raise ValueError("analyze_articles requires at least one article.")

    client = anthropic.Anthropic(api_key=api_key)

    articles_block = _format_articles_for_prompt(articles)
    user_message = USER_PROMPT_TEMPLATE.format(articles_block=articles_block)

    logger.info(f"Sending {len(articles)} articles to Claude ({CLAUDE_MODEL}) for ranking...")

    message = client.messages.create(
        model=CLAUDE_MODEL,
        max_tokens=8192,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    if not message.content or not hasattr(message.content[0], "text"):
        raise ValueError(
            f"Claude returned an unexpected response structure. "
            f"stop_reason={message.stop_reason!r}, content={message.content!r}"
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
