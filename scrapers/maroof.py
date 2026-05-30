import time
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from scrapers import get_chrome_driver

logger = logging.getLogger("maroof_scraper")

def scrape_maroof(query, limit=10, headless=True, progress_callback=None):
    """
    Scrapes electronic stores registered on Maroof (maroof.sa) in Saudi Arabia.
    Extracts: Store Name, Category, Rating, Verified Badge, Official Website, Social Media Links.
    """
    logger.info(f"Starting Maroof.sa scrape for: '{query}' (limit={limit}, headless={headless})")
    if progress_callback:
        progress_callback(f"Starting Saudi Maroof scrape for '{query}'...")

    driver = get_chrome_driver(headless=headless)
    results = []

    try:
        # Load Maroof
        driver.get("https://maroof.sa")
        time.sleep(5)  # Let dynamic scripts load fully

        if progress_callback:
            progress_callback("Maroof loaded. Entering search term...")

        # Find search bar (common classes: input, search, txtSearch)
        search_input = None
        for selector in ['input#txtSearch', 'input[placeholder*="بحث"]', 'input[placeholder*="Search"]', 'input[type="text"]']:
            try:
                search_input = driver.find_element(By.CSS_SELECTOR, selector)
                if search_input:
                    break
            except Exception:
                continue

        if not search_input:
            logger.warning("Could not find search input. Navigating to search URL directly...")
            search_url = f"https://maroof.sa/Search?keyword={query.replace(' ', '+')}"
            driver.get(search_url)
            time.sleep(5)
        else:
            search_input.clear()
            search_input.send_keys(query)
            search_input.send_keys(Keys.ENTER)
            time.sleep(5)

        # Wait for search results
        if progress_callback:
            progress_callback("Search completed. Parsing listing results...")

        # Extract store card links
        profile_links = set()
        cards = []
        
        # Look for card containers
        for card_xpath in [
            '//a[contains(@href, "/businesses/details/") or contains(@href, "/Details/")]',
            '//div[contains(@class, "card")]//a',
            '//a[contains(@class, "business-card")]'
        ]:
            try:
                elems = driver.find_elements(By.XPATH, card_xpath)
                for el in elems:
                    href = el.get_attribute("href")
                    if href and href not in profile_links:
                        profile_links.add(href)
                if profile_links:
                    break
            except Exception:
                continue

        profile_links = list(profile_links)[:limit]
        logger.info(f"Found {len(profile_links)} store profile links to scrape.")
        if progress_callback:
            progress_callback(f"Found {len(profile_links)} stores. Opening profiles to extract website links and social media...")

        # Visit each profile link to extract premium data
        for idx, url in enumerate(profile_links):
            if progress_callback:
                progress_callback(f"Scraping store {idx + 1}/{len(profile_links)}: Fetching profile details...")

            try:
                driver.get(url)
                time.sleep(3)

                # Store Name
                name = ""
                for name_xpath in ['//h1', '//h2', '//div[contains(@class, "store-name")]']:
                    try:
                        name_elem = driver.find_element(By.XPATH, name_xpath)
                        if name_elem.text:
                            name = name_elem.text.strip()
                            break
                    except Exception:
                        continue

                if not name:
                    name = driver.title.split("-")[0].strip()

                logger.info(f"Parsing store profile: {name}")

                # Official Website / Store Link (Crucial for lead generation!)
                website = ""
                for web_xpath in [
                    '//a[contains(@class, "store-link") or contains(@class, "website")]',
                    '//a[contains(@href, "http") and not(contains(@href, "maroof.sa")) and not(contains(@href, "twitter.com")) and not(contains(@href, "instagram.com")) and not(contains(@href, "snapchat.com"))]',
                    '//div[contains(@class, "website")]//a',
                    '//a[@target="_blank" and contains(text(), ".")]'
                ]:
                    try:
                        web_elem = driver.find_element(By.XPATH, web_xpath)
                        href = web_elem.get_attribute("href")
                        if href and "maroof.sa" not in href and "thiqah" not in href:
                            website = href
                            break
                    except Exception:
                        continue

                # Category
                category = "E-Commerce Store"
                try:
                    cat_elem = driver.find_element(By.XPATH, '//span[contains(@class, "category") or contains(@class, "genre")]')
                    if cat_elem.text:
                        category = cat_elem.text.strip()
                except Exception:
                    pass

                # Rating
                rating = "N/A"
                try:
                    rating_elem = driver.find_element(By.XPATH, '//div[contains(@class, "rating") or contains(@class, "stars")]')
                    if rating_elem.text:
                        rating = rating_elem.text.strip()
                except Exception:
                    pass

                # Verified badge
                verified = "No"
                try:
                    # Look for Golden Certificate badge or Ministry of Commerce verification tag
                    badge = driver.find_element(By.XPATH, '//*[contains(@class, "gold") or contains(@class, "verify") or contains(text(), "موثق")]')
                    if badge:
                        verified = "Yes (Golden Badge)"
                except Exception:
                    pass

                # Social Media handles (Instagram, Twitter, Snapchat, WhatsApp)
                socials = []
                for social_xpath in ['//a[contains(@href, "instagram.com")]', '//a[contains(@href, "twitter.com")]', '//a[contains(@href, "snapchat.com")]']:
                    try:
                        social_elem = driver.find_element(By.XPATH, social_xpath)
                        href = social_elem.get_attribute("href")
                        if href:
                            socials.append(href)
                    except Exception:
                        continue
                
                socials_str = ", ".join(socials) if socials else "None listed"

                store_data = {
                    "name": name,
                    "phone": socials_str,  # We can place social handles in phone/contact column for dashboard
                    "address": "Saudi Arabia",
                    "website": website if website else "No direct link",
                    "rating": rating,
                    "reviews_count": verified,  # Repurpose column for verification badge
                    "category": category,
                    "url": url,
                    "source": "Maroof (Saudi E-Commerce)"
                }

                results.append(store_data)
                logger.info(f"Successfully scraped Maroof Store: {name} | Website: {website}")

            except Exception as e:
                logger.error(f"Error scraping Maroof store details at {url}: {e}")

        if progress_callback:
            progress_callback(f"Maroof scrape completed! Scraped {len(results)} electronic stores.")

    except Exception as e:
        logger.error(f"Error in Maroof scraper: {e}")
        if progress_callback:
            progress_callback(f"Scraper error: {e}")
    finally:
        driver.quit()

    return results

if __name__ == "__main__":
    import json
    data = scrape_maroof("ملابس", limit=2, headless=True)
    print(json.dumps(data, indent=2, ensure_ascii=False))
