import json
import os
import sys
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Literal
import feedparser
from google import genai
from google.genai import types
from pydantic import BaseModel, Field

RSS_FEEDS = {
    "BBC World": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "NPR World": "https://feeds.npr.org/1004/rss.xml",
    "Al Jazeera": "https://www.aljazeera.com/xml/rss/all.xml",
    "The Hindu": "https://www.thehindu.com/news/national/feeder/default.rss",
    "TechCrunch": "https://techcrunch.com/feed/",
}

CATEGORY_ORDER = {
    "World": 1,
    "India": 2,
    "Technology": 3,
    "Economy": 4,
}


class SourcePerspective(BaseModel):
    outlet: str = Field(description="Name of the news outlet")
    headline: str = Field(description="Original or summarized headline from this outlet")
    angle: str = Field(description="1-sentence summary of how this outlet frames or emphasizes the story")
    url: str = Field(description="Link to the article")


class ClusteredStory(BaseModel):
    topic_headline: str = Field(description="Neutral, objective newspaper headline summarizing the event")
    category: Literal["World", "India", "Technology", "Economy"] = Field(
        description="Single best-fitting section from: World, India, Technology, Economy"
    )
    importance_score: int = Field(
        ge=1,
        le=100,
        description="Editorial importance/relevance score from 1 to 100 based on global/national impact and multi-outlet coverage"
    )
    published_at: str = Field(
        description="ISO 8601 UTC timestamp of the most recent development or article for this event (e.g., 2026-12-05T06:30:00Z)"
    )
    neutral_summary: str = Field(description="2-3 sentence factual synthesis combining all sources")
    coverage_comparison: str = Field(description="Concise comparison noting differences in tone, focus, or missing details across the outlets")
    sources: list[SourcePerspective]


class DailyEdition(BaseModel):
    editor_brief: str = Field(description="A 2-sentence overview of today's biggest themes")
    stories: list[ClusteredStory]


def parse_entry_timestamp(entry) -> str:
    for field in ("published", "updated"):
        raw = entry.get(field)
        if raw:
            try:
                dt = parsedate_to_datetime(raw)
                return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            except Exception:
                pass
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def collect_raw_articles(limit_per_feed=14):
    articles = []
    for outlet, url in RSS_FEEDS.items():
        feed = feedparser.parse(url)
        for entry in feed.entries[:limit_per_feed]:
            articles.append({
                "outlet": outlet,
                "title": entry.get("title", ""),
                "summary": entry.get("summary", "")[:400],
                "link": entry.get("link", ""),
                "published_at": parse_entry_timestamp(entry),
            })
    return articles


def load_existing_stories(path="data/news.json") -> list[dict]:
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data.get("stories", [])
    except Exception:
        return []


def sort_stories(stories: list[dict]) -> list[dict]:
    def sort_key(s: dict):
        cat_rank = CATEGORY_ORDER.get(s.get("category", "World"), 99)
        importance = int(s.get("importance_score", 50))
        pub_ts = s.get("published_at", "")
        # Primary: Category ascending; Secondary: Importance descending; Tertiary: Timestamp descending
        # Invert timestamp characters or parse epoch for descending sort
        try:
            dt = datetime.fromisoformat(pub_ts.replace("Z", "+00:00"))
            epoch = dt.timestamp()
        except Exception:
            epoch = 0.0
        return (cat_rank, -importance, -epoch)

    return sorted(stories, key=sort_key)


def main():
    mode = os.environ.get("RUN_MODE", "daily").strip().lower()
    if len(sys.argv) > 1:
        mode = sys.argv[1].strip().lower()

    client = genai.Client()
    existing_stories = load_existing_stories() if mode in ("refresh", "search_more") else []
    existing_headlines = [s.get("topic_headline", "") for s in existing_stories]

    if mode == "search_more":
        # Live web search expansion via Gemini 4 Hydrogen + Google Search grounding
        prompt = f"""
        You are the editor-in-chief of a daily comparative newspaper.
        Use Google Search to find 6 to 8 significant, verifiable news stories from the past 24 hours across World, India, Technology, and Economy that are NOT already covered in our current edition.

        Already covered headlines (DO NOT duplicate these):
        {json.dumps(existing_headlines, indent=2)}

        Requirements:
        1. For each new story, compare at least 2 credible news outlets reporting on the same event.
        2. Assign a category from ["World", "India", "Technology", "Economy"].
        3. Assign an 'importance_score' (1-100) reflecting real-world significance and breadth of coverage.
        4. Provide 'published_at' as an ISO 8601 UTC timestamp (e.g., 2026-12-05T08:15:00Z).
        5. Include valid source URLs from the search results.
        """

        response = client.models.generate_content(
            model="gemini-4-hydrogen",
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())],
                response_mime_type="application/json",
                response_schema=DailyEdition,
                thinking_config=types.ThinkingConfig(thinking_level="medium"),
            ),
        )
    else:
        # 'daily' (full rebuild) or 'refresh' (midday incremental update from RSS feeds)
        raw_articles = collect_raw_articles()
        if not raw_articles:
            raise RuntimeError("No articles fetched from RSS feeds.")

        dedup_instruction = ""
        if mode == "refresh" and existing_headlines:
            dedup_instruction = f"""
            5. IMPORTANT (Midday Refresh): Only return NEW developments or stories NOT already covered in this existing list:
            {json.dumps(existing_headlines, indent=2)}
            Aim for 5-10 fresh stories.
            """

        prompt = f"""
        You are the editor-in-chief of a daily comparative newspaper.
        Below is a list of raw RSS articles collected from multiple outlets.

        Tasks:
        1. Group articles covering the SAME underlying news event or closely related development.
        2. Assign each story a category from ["World", "India", "Technology", "Economy"].
        3. Assign an 'importance_score' (1-100) based on global/national impact and how many outlets cover it.
        4. Set 'published_at' to the latest ISO 8601 UTC timestamp among the grouped articles.
        5. Write a neutral summary and a sharp 'coverage_comparison' explaining differences in framing, tone, or details.
        6. Preserve the exact URLs provided in the input.
        {dedup_instruction}

        Raw Articles:
        {json.dumps(raw_articles, indent=2)}
        """

        response = client.models.generate_content(
            model="gemini-4-hydrogen",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=DailyEdition,
                thinking_config=types.ThinkingConfig(thinking_level="medium"),
            ),
        )

    new_edition = json.loads(response.text)
    new_stories = new_edition.get("stories", [])

    if mode in ("refresh", "search_more") and existing_stories:
        seen = {s.get("topic_headline", "").strip().lower() for s in existing_stories}
        merged = list(existing_stories)
        for s in new_stories:
            key = s.get("topic_headline", "").strip().lower()
            if key and key not in seen:
                merged.append(s)
                seen.add(key)
        final_stories = sort_stories(merged)
        editor_brief = new_edition.get("editor_brief") or "Updated edition with latest developments."
    else:
        final_stories = sort_stories(new_stories)
        editor_brief = new_edition.get("editor_brief", "")

    edition_data = {
        "generated_at": datetime.now(timezone.utc).strftime("%B %d, %Y • %H:%M UTC"),
        "last_mode": mode,
        "editor_brief": editor_brief,
        "stories": final_stories,
    }

    os.makedirs("data", exist_ok=True)
    with open("data/news.json", "w", encoding="utf-8") as f:
        json.dump(edition_data, f, indent=2, ensure_ascii=False)

    print(f"Mode={mode} | Total stories in edition: {len(final_stories)}")


if __name__ == "__main__":
    main()
