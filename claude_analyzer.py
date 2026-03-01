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

# ─── OUTPUT SETTINGS ──────────────────────────────────────────────────────────
# Claude is asked for CANDIDATES_COUNT articles so the diversity filter has room
# to enforce MAX_PER_SOURCE. The final output is always TARGET_RESULTS articles.
TARGET_RESULTS = 10    # articles in the final digest
MAX_PER_SOURCE = 2     # max articles from any single source in the final 10
CANDIDATES_COUNT = 15  # how many Claude ranks before the diversity filter runs

# ─── PROMPT ────────────────────────────────────────────────────────────────────
# Edit this block to change how Claude scores and ranks articles.
# The {articles_block} placeholder is filled in at runtime with the fetched articles.

SYSTEM_PROMPT = f"""You are a content strategist helping a senior B2B marketing leader identify the best articles to inspire LinkedIn posts.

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

You must return a JSON array of exactly {CANDIDATES_COUNT} articles, ranked 1 (best) through {CANDIDATES_COUNT}. Return ONLY the JSON array — no markdown fences, no preamble, no explanation.

Each object in the array must have exactly these fields:
- "rank": integer 1-{CANDIDATES_COUNT}
- "title": string — exact article title
- "source": string — publication name
- "summary": string — 2-3 sentences covering the key points
- "linkedin_angle": string — the specific hook or angle the user could build a post around
- "ranking_rationale": string — one sentence explaining why this article ranked where it did
- "hashtags": array of 3-5 strings, each starting with #
"""

# NOTE: The "15" below must match CANDIDATES_COUNT above. Using .format() here so
# {articles_block} is filled at call time — keep double braces if you add other f-string vars.
USER_PROMPT_TEMPLATE = f"""Here are the articles to score and rank:

{{articles_block}}

Return all {CANDIDATES_COUNT} as a JSON array, ranked best to worst. Rank 1 is the best article for inspiring a LinkedIn post given the criteria above. You must include exactly {CANDIDATES_COUNT} items."""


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


def _apply_diversity_filter(
    ranked: list[dict],
    max_per_source: int = MAX_PER_SOURCE,
    target_count: int = TARGET_RESULTS,
) -> list[dict]:
    """
    Enforce source diversity: no single source appears more than max_per_source times.

    Walks Claude's ranked candidates in order, skipping any article whose source
    has already hit the cap. Stops once target_count articles are selected.
    Re-numbers the 'rank' field 1 through N on the returned list.
    """
    source_counts: dict[str, int] = {}
    result = []

    for article in ranked:
        source = article.get("source", "")
        if source_counts.get(source, 0) < max_per_source:
            result.append(article)
            source_counts[source] = source_counts.get(source, 0) + 1
        if len(result) == target_count:
            break

    # Re-number ranks sequentially after filtering (rank 1 = best remaining)
    return [{**article, "rank": i} for i, article in enumerate(result, 1)]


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

    logger.info(f"Claude returned {len(ranked)} candidates. Applying diversity filter...")
    ranked = _apply_diversity_filter(ranked)

    if len(ranked) < TARGET_RESULTS:
        logger.warning(
            f"Diversity filter returned only {len(ranked)} articles (target: {TARGET_RESULTS}). "
            f"This can happen if fewer total articles were fetched than usual."
        )

    logger.info(f"Final digest: {len(ranked)} articles (max {MAX_PER_SOURCE} per source).")
    return ranked
