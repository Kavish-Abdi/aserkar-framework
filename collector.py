import os
import re
import json
import time
import feedparser
import sys
from datetime import datetime, timedelta
from crewai import LLM
import wargame_engine

gemini_model = LLM(
    model="gemini/gemini-3.6-flash",
    api_key=os.environ.get("GEMINI_API_KEY")
)

CONFIG_PATH = "data/config.json"

DEFAULT_CHANNELS = [
    {"name": "Supply Chain Brain", "url": "https://www.supplychainbrain.com/rss", "enabled": True},
    {"name": "Logistics Management", "url": "https://feeds.feedburner.com/logisticsmgmt/latest", "enabled": True},
    {"name": "Procure Insights", "url": "https://procureinsights.com/feed/", "enabled": True},
    {"name": "Wall Street Journal (Google News)", "url": "https://news.google.com/rss/search?q=wall+street+journal+supply+chain+logistics", "enabled": True},
    {"name": "FreightWaves", "url": "https://www.freightwaves.com/feed", "enabled": True},
    {"name": "The Loadstar", "url": "https://theloadstar.com/feed/", "enabled": True},
    {"name": "Supply Chain Dive", "url": "https://www.supplychaindive.com/feeds/news/", "enabled": True},
    {"name": "Railway Age", "url": "https://www.railwayage.com/feed/", "enabled": True},
    {"name": "RailFreight.com", "url": "https://www.railfreight.com/feed/", "enabled": True},
    {"name": "Railway-News", "url": "https://railway-news.com/feed/", "enabled": True},
]

DEFAULT_KEYWORDS = [
    "disruption", "shortage", "delay", "tariff", "strike", "climate",
    "weather", "geopolitics", "risk", "labor", "capacity", "hurricane",
    "war", "embargo", "cyberattack", "bottleneck",
    "packaged food", "fmcg", "food and beverage", "grocery", "cold chain",
    "perishable", "rail", "railway", "freight train", "locomotive",
    "road logistics", "trucking", "warehouse", "automation", "iot",
    "resilience", "mitigation", "single source", "regulatory",
    "artificial intelligence", "machine learning", "digital maturity",
    "visibility", "maritime", "ports", "containerization", "strategic sourcing"
]

def load_config():
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r") as f:
                cfg = json.load(f)
            if "channels" not in cfg and "rss_urls" in cfg:
                cfg["channels"] = [
                    {"name": f"Channel {i+1}", "url": url, "enabled": True}
                    for i, url in enumerate(cfg["rss_urls"])
                ]
            if "channels" not in cfg:
                cfg["channels"] = DEFAULT_CHANNELS
            if "target_keywords" not in cfg:
                cfg["target_keywords"] = DEFAULT_KEYWORDS
            return cfg
        except json.JSONDecodeError:
            pass
    return {
        "channels": DEFAULT_CHANNELS,
        "target_keywords": DEFAULT_KEYWORDS
    }

config = load_config()

def extract_entry_image(entry):
    if hasattr(entry, "media_content") and entry.media_content:
        for m in entry.media_content:
            if m.get("url"):
                return m["url"]
    if hasattr(entry, "media_thumbnail") and entry.media_thumbnail:
        for m in entry.media_thumbnail:
            if m.get("url"):
                return m["url"]
    if hasattr(entry, "enclosures") and entry.enclosures:
        for enc in entry.enclosures:
            if enc.get("href") and "image" in enc.get("type", "image"):
                return enc["href"]
    summary = entry.get("summary") or entry.get("description") or ""
    match = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', summary)
    if match:
        return match.group(1)
    return None

def is_published_in_window(entry, days=8):
    parsed_time = getattr(entry, "published_parsed", None) or getattr(entry, "updated_parsed", None)
    if parsed_time:
        try:
            entry_dt = datetime.fromtimestamp(time.mktime(parsed_time))
            return entry_dt >= datetime.now() - timedelta(days=days)
        except Exception:
            return True
    return True

def is_relevant_article(entry):
    target_keywords = config.get("target_keywords", [])
    content_block = f"{entry.title} {entry.get('summary', '')}".lower()
    return any(keyword in content_block for keyword in target_keywords)

def synthesize_with_retry(prompt, max_retries=15, initial_delay=20):
    delay = initial_delay
    for attempt in range(1, max_retries + 1):
        try:
            print(f"Master Synthesis: Attempt {attempt} of {max_retries}...")
            response = gemini_model.call([{"role": "user", "content": prompt}])
            if response and "Error generating synthesis" not in str(response) and "503" not in str(response):
                return response
            raise Exception(str(response))
        except Exception as e:
            print(f"Attempt {attempt} failed: {str(e)}")
            if attempt == max_retries:
                return "CRITICAL_FAILURE"
            print(f"API busy. Waiting {delay} seconds before retrying...")
            time.sleep(delay)
            delay = min(delay * 2, 120)

def synthesize_weekly_report(raw_batch_text):
    prompt = f"""
    You are a Master-level Global Supply Chain Analyst. I am providing you with the complete batch of highly relevant global logistics news published this week.
    Synthesize this complete dataset into a comprehensive 'Weekly Supply Chain Disruption Report'.

    Ensure ALL relevant developments are accounted for across the entire batch. Categorize the intelligence strictly into these five categories, focusing heavily on cascading impacts to RAILWAY INFRASTRUCTURE, PACKAGED FOODS (FMCG), COLD CHAIN LOGISTICS, WAREHOUSE AUTOMATION, and MARITIME PORTS:

    1. Geopolitics & Trade Policy
    2. Natural Disasters & Climate
    3. Logistics & Infrastructure
    4. Labor & Economic Factors
    5. Public Health & Safety

    CRITICAL CITATION RULE:
    To maintain absolute academic authenticity, EVERY SINGLE bullet point, factual statement, or analytical claim MUST end with an explicit source citation in parentheses at the very end of the line.
    The citation MUST strictly include:
    1. The publication/source name
    2. The exact article title in quotation marks
    3. The publication date

    Required Citation Format:
    ([Publication Name], "[Exact Article Title]", [Month Year])

    Format the output cleanly using professional Markdown headings, bolding, and bullet points. If there is no news for a specific category, state "No significant disruptions reported this week."

    Complete Raw News Batch:
    {raw_batch_text}
    """
    return synthesize_with_retry(prompt)

def gather_and_synthesize():
    channels = config.get("channels", [])
    active_channels = [ch for ch in channels if ch.get("enabled", True)]

    print(f"Gathering macro intelligence batch from {len(active_channels)} active channels...")
    master_text_batch = ""
    total_articles = 0
    article_images = []

    for ch in active_channels:
        rss = ch.get("url", "").strip()
        if not rss:
            continue
        print(f"Scraping: {ch.get('name', rss)}")
        feed = feedparser.parse(rss)
        source_name = ch.get("name") or feed.feed.get("title", "Industry Intelligence")

        for entry in feed.entries:
            if is_published_in_window(entry, days=8) and is_relevant_article(entry):
                summary = entry.get("summary") or entry.get("description") or ""
                pub_date = entry.get("published", "Recent")
                clean_title = entry.title.replace('"', "'")

                master_text_batch += f"Source: {source_name}\nArticle Title: \"{clean_title}\"\nPublished Date: {pub_date}\nSummary: {summary}\n\n"
                total_articles += 1

                img_url = extract_entry_image(entry)
                if img_url and len(article_images) < 12:
                    article_images.append({
                        "title": clean_title[:85],
                        "source": source_name,
                        "url": img_url
                    })

    print(f"Total relevant articles captured: {total_articles} | Images captured: {len(article_images)}")

    if not master_text_batch.strip():
        print("No relevant articles identified within the current cycle window.")
        return

    print("Transmitting article batch to Gemini for Master Synthesis...")
    weekly_report_md = synthesize_weekly_report(master_text_batch)

    print("Transmitting identical batch to Gemini for War Game Generation...")
    wargame_report_data = wargame_engine.generate_wargame_scenario(master_text_batch)

    if weekly_report_md == "CRITICAL_FAILURE" or "error" in wargame_report_data:
        print("API overloaded entirely. Safely aborting to protect database integrity without triggering GitHub failure.")
        sys.exit(0)

    os.makedirs("data", exist_ok=True)
    json_path = "data/intelligence.json"

    existing_data = []
    if os.path.exists(json_path):
        try:
            with open(json_path, "r") as f:
                existing_data = json.load(f)
        except json.JSONDecodeError:
            pass

    new_report = {
        "date_collected": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "articles_analyzed": total_articles,
        "article_images": article_images,
        "master_report": weekly_report_md,
        "wargame_scenario": wargame_report_data
    }

    existing_data.insert(0, new_report)

    with open(json_path, "w") as f:
        json.dump(existing_data, f, indent=4)

    print("Weekly Master Synthesis & War Game Scenario archived successfully.")

if __name__ == "__main__":
    gather_and_synthesize()
