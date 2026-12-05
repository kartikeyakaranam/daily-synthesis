import json
import os
from datetime import datetime, timezone
import feedparser
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from typing import Literal
from pydantic import BaseModel, Field

# Diverse RSS feeds so Gemini 4 Hydrogen can cluster & compare coverage of the same event
RSS_FEEDS = {
    "BBC World": "https://feeds.bbci.co.uk/news/world/rss.xml",
    "NPR World": "https://feeds.npr.org/1004/rss.xml",
    "Al Jazeera": "https://www.aljazeera.com/xml/rss/all.xml",
    "The Hindu": "https://www.thehindu.com/news/national/feeder/default.rss",
    "TechCrunch": "https://techcrunch.com/feed/",
}

class SourcePerspective(BaseModel):
    outlet: str = Field(description="Name of the news outlet")
    headline: str = Field(description="Original or summarized headline from this outlet")
    angle: str = Field(description="1-sentence summary of how this outlet frames or emphasizes the story")
    url: str = Field(description="Link to the article")

class ClusteredStory(BaseModel):
    topic_headline: str = Field(description="Neutral, objective newspaper headline summarizing the event")
    category: Literal["World", "India", "Technology", "Economy"] = Field(
        description="Pick the single best-fitting section from: World, India, Technology, Economy"
    )
    neutral_summary: str = Field(description="2-3 sentence factual synthesis combining all sources")
    coverage_comparison: str = Field(description="Concise comparison noting differences in tone, focus, or missing details across the outlets")
    sources: list[SourcePerspective]
class DailyEdition(BaseModel):
    editor_brief: str = Field(description="A 2-sentence morning overview of today's biggest themes")
    stories: list[ClusteredStory]

def collect_raw_articles(limit_per_feed=12):
    articles = []
    for outlet, url in RSS_FEEDS.items():
        feed = feedparser.parse(url)
        for entry in feed.entries[:limit_per_feed]:
            articles.append({
                "outlet": outlet,
                "title": entry.get("title", ""),
                "summary": entry.get("summary", "")[:400],
                "link": entry.get("link", "")
            })
    return articles

def main():
    raw_articles = collect_raw_articles()
    if not raw_articles:
        raise RuntimeError("No articles fetched from RSS feeds.")

    # Automatically reads GEMINI_API_KEY from environment variables
    client = genai.Client()

    prompt = f"""
    You are the editor-in-chief of a daily comparative newspaper.
    Below is a list of raw RSS articles collected today from multiple outlets.
    
    Tasks:
    1. Group articles that cover the SAME underlying news event or closely related development.
    2. Prioritize stories covered by 2 or more outlets first, followed by major standalone breaking news (aim for 15-20 total stories).
    3. For each story, write a neutral summary and a sharp 'coverage_comparison' explaining how the outlets differ in framing, emphasis, or details.
    4. Preserve the exact URLs provided in the input.

    Raw Articles:
    {json.dumps(raw_articles, indent=2)}
    """

    response = client.models.generate_content(
        model="gemini-4-hydrogen",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=DailyEdition,
            temperature=0.3,
        ),
    )

    edition_data = json.loads(response.text)
    edition_data["generated_at"] = datetime.now(timezone.utc).strftime("%B %d, %Y • %H:%M UTC")

    os.makedirs("data", exist_ok=True)
    with open("data/news.json", "w", encoding="utf-8") as f:
        json.dump(edition_data, f, indent=2, ensure_ascii=False)

    print(f"Successfully generated {len(edition_data['stories'])} clustered stories.")

if __name__ == "__main__":
    main()
