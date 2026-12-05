# The Daily Synthesis — Automated Multi-Source Comparative Newspaper

**The Daily Synthesis** is a serverless, automated web newspaper that acts as a daily replacement for a traditional print paper. Instead of listing raw links from a single outlet, it aggregates news from multiple international and national RSS feeds, uses **Gemini 4 Hydrogen** to cluster articles covering the same underlying event, synthesizes an objective summary, and highlights how different outlets frame the story.

---

## Key Features

* **Multi-Source Story Clustering & Framing Analysis:** Groups articles reporting on the same event across outlets (e.g., BBC World, NPR, Al Jazeera, The Hindu, TechCrunch) and generates a neutral brief alongside a side-by-side **Coverage Comparison**.
* **Deterministic 3-Tier Editorial Sorting:** Every story in the edition is sorted consistently on both the backend and frontend by:
  1. **Category Order:** `World` → `India` → `Technology` → `Economy`
  2. **Editorial Importance (`1–100`):** Ranked by global/national impact and breadth of multi-outlet coverage
  3. **Recency (`published_at`):** Newest developments first within the same priority tier
* **Category Filtering & Incremental Pagination:** Displays a clean newspaper grid with category filter tabs (`All`, `World`, `India`, `Technology`, `Economy`) and loads stories in batches of 6 via **Show More Stories**.
* **Automated Schedule + On-Demand Browser Triggers:** Runs automatically twice a day via GitHub Actions and supports on-demand **Midday Refresh** and **Live Web Search** directly from the webpage.

---

## Tech Stack

| Layer | Technology | Role in Architecture |
| :--- | :--- | :--- |
| **AI & Grounding** | **Gemini 4 Hydrogen** (`gemini-4-hydrogen`) | Clusters raw RSS items, scores relevance, compares outlet framing via Structured Outputs, and runs live web searches with Google Search grounding. |
| **SDK & Validation** | **Python 3.11**, `google-genai`, `pydantic`, `feedparser` | Parses RSS XML feeds, enforces strict JSON schemas via Pydantic models, deduplicates stories, and writes `data/news.json`. |
| **Automation & CI/CD** | **GitHub Actions** | Runs scheduled cron jobs and manual/API-triggered `workflow_dispatch` runs, committing updated JSON back to the repository. |
| **Frontend** | **HTML5, CSS3, Vanilla JavaScript (ES6+)** | Responsive editorial layout with client-side sorting, filtering, pagination, and GitHub REST API workflow polling. |
| **Hosting** | **GitHub Pages** | Serves the static site and `data/news.json` directly from the `main` branch at zero cost. |

---

## Execution Modes (`RUN_MODE`)

The ingestion pipeline (`scripts/fetch_and_compare.py`) operates in three distinct modes controlled by the `RUN_MODE` environment variable or CLI argument:

| Mode | Trigger | Behavior |
| :--- | :--- | :--- |
| **`daily`** | Scheduled daily at **00:30 UTC (6:00 AM IST)** or manual workflow run | Performs a full morning reset. Fetches the latest articles from all configured RSS feeds, clusters and compares perspectives, sorts them, and overwrites `data/news.json`. |
| **`refresh`** | Scheduled daily at **07:30 UTC (1:00 PM IST)** or clicking **`↻ Refresh Edition`** on the site | Performs an incremental midday update. Re-scans RSS feeds, filters out headlines already present in `data/news.json`, merges only new stories, and re-sorts the edition. |
| **`search_more`** | Clicking **`🔍 Search Web for More News`** on the site or manual workflow run | Expands beyond RSS feeds using Gemini's **Google Search tool** to discover 6–8 additional verified stories from the past 24 hours across categories, compares at least two outlets per story, deduplicates, and appends them. |

---

## Repository Structure

```text
daily-synthesis/
├── .github/
│   └── workflows/
│       └── daily_update.yml      # Cron schedules (6 AM & 1 PM IST) + workflow_dispatch inputs
├── scripts/
│   ├── fetch_and_compare.py      # RSS collector, Gemini 4 Hydrogen analyzer, deduplicator & sorter
│   └── requirements.txt          # Python dependencies (feedparser, google-genai, pydantic)
├── data/
│   └── news.json                 # Auto-generated structured edition read by the frontend
├── index.html                    # Newspaper UI, category tabs, pagination & GitHub API trigger modal
├── style.css                     # Print-inspired responsive editorial stylesheet
└── README.md                     # Project documentation
```

---

## Setup & Deployment Guide

### 1. Fork or Push to a Public GitHub Repository
Ensure all files—including `.github/workflows/daily_update.yml`—are pushed to the `main` branch of a **Public** repository (required for free GitHub Pages hosting).

### 2. Configure Repository Secrets & Permissions
1. Generate a free API key from [Google AI Studio](https://aistudio.google.com/).
2. In your GitHub repository, go to **Settings → Secrets and variables → Actions → New repository secret** and add:
   * **Name:** `GEMINI_API_KEY`
   * **Secret:** *Your Google AI Studio API key*
3. Go to **Settings → Actions → General → Workflow permissions**, select **Read and write permissions**, and click **Save** so GitHub Actions can commit updated `data/news.json` files.

### 3. Enable GitHub Pages
1. Go to **Settings → Pages**.
2. Under **Build and deployment**, set **Source** to **Deploy from a branch**.
3. Select **Branch:** `main` and **Folder:** `/ (root)`, then click **Save**.
4. Your site will be live at `https://<your-username>.github.io/<your-repo-name>/`.

### 4. Enable In-Browser Live Triggers (Optional)
Because GitHub Pages is static, clicking **`↻ Refresh Edition`** or **`🔍 Search Web for More News`** triggers your GitHub Actions workflow via the GitHub REST API (`POST /repos/{owner}/{repo}/actions/workflows/daily_update.yml/dispatches`):
1. Go to **GitHub Developer Settings → Personal access tokens → Fine-grained tokens → Generate new token**.
2. Restrict access to **Only select repositories** (pick this repo) and set **Actions** permission to **Read and write**.
3. Open your live webpage, click **`⚙ Setup Live Trigger`** in the top bar, and enter `owner/repo` along with your token.
   * *Security Note:* Your token is stored exclusively in your browser's `localStorage` and is never uploaded or committed to the repository.

---

## Customization

* **Change News Outlets:** Edit the `RSS_FEEDS` dictionary at the top of `scripts/fetch_and_compare.py`.
* **Adjust Initial Story Count:** Update `const PAGE_SIZE = 6;` in `index.html` to change how many stories load initially and per **Show More Stories** click.
* **Modify Update Schedule:** Edit the cron expressions in `.github/workflows/daily_update.yml` (all GitHub Actions cron schedules use UTC).