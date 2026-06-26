import json
import re
import time
import pandas as pd
from playwright.sync_api import sync_playwright

# Core endpoints configuration
BASE_URL = "https://app.verama.com"
SEARCH_URL = f"{BASE_URL}/job-requests"

def scrape_ework_assignments():
    scraped_jobs = []
    
    print("🚀 Initializing headless browser engine...")
    with sync_playwright() as p:
        # Launch browser with a standard human-like desktop user agent
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        
        print(f"🔍 Accessing marketplace directory at: {SEARCH_URL}")
        try:
            page.goto(SEARCH_URL, wait_until="networkidle", timeout=60000)
            page.wait_for_timeout(3000)  # Extra buffer to ensure SPA data completes hydration
        except Exception as e:
            print(f"❌ Failed to load main page: {e}")
            browser.close()
            return

        # Locate individual assignment links matching the internal paths
        print("📇 Aggregating job listing endpoints...")
        href_elements = page.locator("a[href*='/job-requests/']").all_hrefs()
        
        # Deduplicate the target links array
        target_urls = []
        for url in set(href_elements):
            full_url = url if url.startswith("http") else f"{BASE_URL}{url}"
            target_urls.append(full_url)
            
        print(f"📋 Identified {len(target_urls)} unique open job postings.")
        
        # Iterating through every ad details layout
        for idx, job_url in enumerate(target_urls, start=1):
            try:
                print(f"⏱️ [{idx}/{len(target_urls)}] Extraction process active for: {job_url}")
                page.goto(job_url, wait_until="networkidle")
                page.wait_for_timeout(1500)  # Gentle spacing block to remain a respectful consumer
                
                # Dynamic metadata extraction based on standard semantic tags
                title = page.locator("h1").inner_text() if page.locator("h1").count() > 0 else "N/A"
                full_body_text = page.locator("body").inner_text()
                
                # Isolate Ework's system Reference codes (e.g., JR-12345 or JR-52170)
                jr_match = re.search(r"JR-\d+", full_body_text)
                jr_id = jr_match.group(0) if jr_match else f"UNKNOWN-{idx}"
                
                # Fallback capture rules to grab descriptive blocks
                description_block = ""
                if page.locator("main").count() > 0:
                    description_block = page.locator("main").inner_text()
                else:
                    description_block = full_body_text

                job_record = {
                    "job_id": jr_id.strip(),
                    "title": title.strip(),
                    "source_url": job_url,
                    "description_summary": description_block.replace("\n", " ").strip()[:1500] # Clean up format
                }
                scraped_jobs.append(job_record)
                
            except Exception as inner_err:
                print(f"⚠️ Skipping error case on URL {job_url}: {inner_err}")
                continue
                
        browser.close()

    # Data saving step
    if scraped_jobs:
        save_scraped_data(scraped_jobs)
    else:
        print("❌ Data collection stream returned empty results.")

def save_scraped_data(data_list):
    print("\n💾 Structuring collected files...")
    
    # 1. Output cleanly formatted JSON
    json_filename = "ework_listings_export.json"
    with open(json_filename, "w", encoding="utf-8") as f:
        json.dump(data_list, f, ensure_ascii=False, indent=4)
    print(f"✅ Exported JSON dataset straight to -> {json_filename}")
    
    # 2. Output Analysis Ready CSV via Pandas
    csv_filename = "ework_listings_export.csv"
    df = pd.DataFrame(data_list)
    df.to_csv(csv_filename, index=False, encoding="utf-8-sig")
    print(f"✅ Exported flat tabular CSV file straight to -> {csv_filename}")

if __name__ == "__main__":
    start_time = time.time()
    scrape_ework_assignments()
    print(f"\n✨ Operation complete. Execution took: {round(time.time() - start_time, 2)} seconds.")