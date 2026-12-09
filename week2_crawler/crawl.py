import json
import os
from datetime import datetime, timezone
from urllib.parse import urljoin
from playwright.sync_api import sync_playwright

def crawl_headlines(output_path: str = "data/raw_signals.json", target_count: int = 10):
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    results = []

    print(f"Launching Playwright Chromium browser to crawl {target_count} East Africa headlines...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )

        # East Africa news portal covering Kenya, Ethiopia, and the wider Horn of Africa.
        # Swap to /kenya/, /ethiopia/, or /governance/ using the exact same selectors.
        target_url = "https://allafrica.com/eastafrica/"
        print(f"Navigating to {target_url}...")
        page.goto(target_url, wait_until="domcontentloaded", timeout=25000)

        # Extract top regional stories
        story_elements = page.query_selector_all("ul.stories li")
        for el in story_elements:
            if len(results) >= target_count:
                break

            link_el = el.query_selector("a")
            headline_el = el.query_selector(".headline")
            if not link_el or not headline_el:
                continue
            if "premium-post-item" in (link_el.get_attribute("class") or ""):
                continue

            location_el = el.query_selector(".location")
            location = location_el.inner_text().strip() if location_el else ""
            headline = headline_el.inner_text().strip()
            title = f"{location} {headline}".strip()

            href = link_el.get_attribute("href") or ""
            url = urljoin(target_url, href)

            source_el = el.query_selector(".source")
            source = source_el.inner_text().strip().strip("()") if source_el else ""

            results.append({
                "id": len(results) + 1,
                "title": title,
                "url": url,
                "source": source or "allafrica.com",
                "crawled_at": datetime.now(timezone.utc).isoformat()
            })

        browser.close()

    print(f"Successfully scraped {len(results)} signals.")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"Saved raw signals to {output_path}")
    return results

if __name__ == "__main__":
    signals = crawl_headlines()
    print("\nSample extracted signals:")
    for s in signals[:3]:
        print(f"- [{s['id']}] {s['title']} ({s['source']})")
