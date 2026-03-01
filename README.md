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
