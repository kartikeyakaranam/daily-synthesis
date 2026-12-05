# The Daily Synthesis

An automated, serverless daily digital newspaper designed as a calm, scannable print substitute. Built to eliminate media echo chambers, **The Daily Synthesis** aggregates multi-source RSS feeds and live web search results, clusters overlapping coverage of the same event using **Gemini 4 Hydrogen** (`gemini-4-hydrogen`), and presents a neutral synthesis alongside side-by-side outlet framing comparisons.

* **Live Edition (Production):** <https://daily-synthesis.pages.dev>

## Key Features

* **Multi-Source Event Clustering & Framing Analysis:** Groups coverage of identical news events across Indian and international outlets, generating an objective summary, an editorial comparison of how each outlet frames the story, and direct source links.

* **Deterministic 3-Tier Editorial Ranking:** Stories are ordered deterministically by **Category** (`World` → `India` → `Technology` → `Economy`), **Importance Score** (`1–100`), and **Recency** (`published_at`), ensuring top stories stay predictable and easy to scan.

* **Category Filtering & Batched Reading:** Interactive tabs (`All`, `World`, `India`, `Technology`, `Economy`) paired with progressive 6-story pagination (`Show More Stories`) prevent information overload.

* **Zero-Auth On-Demand Updates:** Visitors can click **↻ Refresh Edition** (incremental midday RSS pull) or **🔍 Search Web for More News** (live web discovery via Gemini's Google Search grounding) directly in the browser—with no login, API keys, or GitHub tokens required on the client side.

## System Architecture

The application runs on a zero-maintenance, serverless pipeline split across **GitHub Actions** (scheduled & on-demand Python compute) and **Cloudflare Pages** (global edge hosting + serverless API proxy):

```
┌───────────────────────────┐      POST /api/trigger       ┌──────────────────────────────────┐
│   Static Frontend         │ ───────────────────────────► │   Cloudflare Pages Function      │
│   (index.html, style.css) │                              │   (functions/api/trigger.js)     │
└─────────────▲─────────────┘                              └────────────────┬─────────────────┘
              │ Auto-deploys on commit                                      │ workflow_dispatch
              │                                                             ▼
┌─────────────┴─────────────┐      Commits data/news.json  ┌──────────────────────────────────┐
│   GitHub Repository       │ ◄─────────────────────────── │   GitHub Actions Runner          │
│   (main branch)           │                              │   (scripts/fetch_and_compare.py) │
└───────────────────────────┘                              └────────────────┬─────────────────┘
                                                                            │ google-genai SDK
                                                                            ▼
                                                           ┌──────────────────────────────────┐
                                                           │   Gemini 4 Hydrogen              │
                                                           │   Structured Outputs + Search    │
                                                           └──────────────────────────────────┘

```

### Repository Structure

```
├── index.html                        # Newspaper UI, deterministic sorting, filtering & polling
├── style.css                         # Print-inspired editorial typography and responsive grid
├── functions/
│   └── api/
│       └── trigger.js                # Cloudflare Pages Function proxying GitHub workflow_dispatch
├── scripts/
│   └── fetch_and_compare.py          # RSS ingestion, Gemini 4 Hydrogen clustering & Search grounding
├── data/
│   └── news.json                     # Generated structured edition consumed by the frontend
└── .github/
    └── workflows/
        └── daily_update.yml          # Automated cron schedules (00:30 & 07:30 UTC) + manual modes

```

## Ingestion Modes

| Mode | Trigger | Behavior | 
| ----- | ----- | ----- | 
| **`daily`** | Scheduled (`00:30 UTC` / `06:00 IST`) | Full morning edition build across curated RSS feeds, deduplicated and ranked from scratch. | 
| **`refresh`** | Scheduled (`07:30 UTC` / `13:00 IST`) or **↻ Refresh Edition** button | Incremental midday RSS ingestion that merges newly breaking stories into the active edition. | 
| **`search_more`** | **🔍 Search Web for More News** button | Uses `gemini-4-hydrogen` with Google Search grounding to discover and compare additional stories beyond RSS feeds. | 

## Self-Hosting & Setup

1. **Fork or Clone the Repository:**

   ```
   git clone https://github.com/kartikeyakaranam/daily-synthesis.git
   cd daily-synthesis
   
   ```

2. **Configure GitHub Actions Secret:**

   * In your GitHub repository, go to **Settings → Secrets and variables → Actions** and add **`GEMINI_API_KEY`**.

   * Ensure **Settings → Actions → General → Workflow permissions** is set to **Read and write permissions** so `daily_update.yml` can commit updated `data/news.json` editions.

3. **Deploy to Cloudflare Pages:**

   * Create a **Cloudflare Pages** project connected to your repository (Framework preset: `None`, Build command: empty, Output directory: `/`).

   * Add an encrypted secret named **`GITHUB_PAT`** (a GitHub Personal Access Token with `Actions: Read and write` scope on this repository) under **Settings → Variables and Secrets → Production**, then retry the deployment so `/api/trigger` binds the secret.

## Tech Stack

* **AI & Grounding:** Gemini 4 Hydrogen (`gemini-4-hydrogen`), `google-genai` Python SDK, Pydantic structured outputs, Google Search Grounding

* **Backend & Automation:** Python 3.11, `feedparser`, GitHub Actions (`cron` & `workflow_dispatch`)

* **Frontend & Edge:** Vanilla HTML5/CSS3/ES6+, Cloudflare Pages, Cloudflare Pages Functions