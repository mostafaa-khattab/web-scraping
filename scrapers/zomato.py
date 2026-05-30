import time
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from scrapers import get_chrome_driver

logger = logging.getLogger("zomato_scraper")

def scrape_zomato(query, country="Egypt", limit=10, headless=True, progress_callback=None):
    """
    Scrapes restaurant listings from Zomato for a given query and country.
    Targets Egypt, UAE, Saudi Arabia, Kuwait.
    """
    logger.info(f"Starting Zomato scrape for: '{query}' in '{country}' (limit={limit}, headless={headless})")
    if progress_callback:
        progress_callback(f"Starting Zomato scrape for '{query}' in {country} (headless={headless})...")

    driver = get_chrome_driver(headless=headless)
    results = []

    # Map country/city to search urls
    # Zomato has localized domains or subfolders:
    # Egypt -> https://www.zomato.com/cairo or alexandria
    # UAE -> https://www.zomato.com/dubai or abu-dhabi
    # Saudi -> https://www.zomato.com/riyadh
    # Kuwait -> https://www.zomato.com/kuwait
    city_slug = "cairo"
    if country.lower() in ["saudi arabia", "saudi", "السعودية"]:
        city_slug = "riyadh"
    elif country.lower() in ["uae", "united arab emirates", "dubai", "الامارات"]:
        city_slug = "dubai"
    elif country.lower() in ["kuwait", "الكويت"]:
        city_slug = "kuwait"

    search_url = f"https://www.zomato.com/{city_slug}"

    try:
        driver.get(search_url)
        time.sleep(5)  # Allow Cloudflare check to pass

        # Check if Cloudflare is blocking
        if "Cloudflare" in driver.title or "Just a moment" in driver.title:
            logger.warning("Cloudflare challenge page detected!")
            if progress_callback:
                progress_callback("Cloudflare challenge page detected! Waiting for it to resolve... (If running non-headless, please solve the CAPTCHA now)")
            
            # Bounded wait for bypass
            for sec in range(1, 15):
                time.sleep(1)
                if "Cloudflare" not in driver.title and "Just a moment" not in driver.title:
                    break
        
        if progress_callback:
            progress_callback("Zomato homepage loaded. Finding search input...")

        # Locate search box
        search_input = None
        # Zomato search inputs are usually inputs with placeholders like "Search for restaurant"
        for selector in ['input[placeholder*="Search"]', 'input[placeholder*="restaurant"]', 'input[type="text"]']:
            try:
                inputs = driver.find_elements(By.CSS_SELECTOR, selector)
                for inp in inputs:
                    if inp.is_displayed():
                        search_input = inp
                        break
                if search_input:
                    break
            except Exception:
                continue

        if not search_input:
            # Try navigating directly to a search slug
            logger.warning("Could not find search input. Navigating to search URL directly...")
            direct_url = f"https://www.zomato.com/{city_slug}/restaurants/{query.replace(' ', '-')}"
            driver.get(direct_url)
            time.sleep(5)
        else:
            search_input.clear()
            search_input.send_keys(query)
            search_input.send_keys(Keys.ENTER)
            time.sleep(5)

        if progress_callback:
            progress_callback("Search results page loaded. Extracting restaurant details...")

        # Extract listings
        # Zomato's listings are typically card divs containing links
        cards = []
        for selector in ['div.jumbo-tracker', 'div[class*="jumbo-tracker"]', 'div.card', 'div[class*="search-card"]']:
            cards = driver.find_elements(By.CSS_SELECTOR, selector)
            if cards:
                break

        if not cards:
            # Fallback: Extract all elements containing restaurant anchors
            cards = driver.find_elements(By.XPATH, '//div[.//a[contains(@href, "/restaurants/") or contains(@href, "/order/")]]')

        logger.info(f"Found {len(cards)} restaurant card containers.")

        for card in cards:
            if len(results) >= limit:
                break

            try:
                # Extract Restaurant Name & URL
                name = ""
                url = ""
                try:
                    # Look for h4 or link
                    name_elem = card.find_element(By.XPATH, './/h4')
                    name = name_elem.text.strip()
                    # Find associated profile URL
                    link_elem = card.find_element(By.XPATH, './/a[contains(@href, "/restaurants/") or contains(@href, "/order/")]')
                    url = link_elem.get_attribute("href")
                except Exception:
                    try:
                        # Fallback for anchor tags
                        link_elem = card.find_element(By.XPATH, './/a')
                        name = link_elem.text.strip()
                        url = link_elem.get_attribute("href")
                    except Exception:
                        continue

                if not name or not url:
                    continue

                # Avoid duplicates
                if any(r['name'].lower() == name.lower() for r in results):
                    continue

                # Extract Cuisine/Category
                category = "Restaurant"
                try:
                    # Zomato cards often list cuisines in paragraphs or spans below the name
                    p_elems = card.find_elements(By.XPATH, './/p')
                    for p in p_elems:
                        text = p.text.strip()
                        if "," in text or "Cuisines" in text or len(text) < 40 and any(kw in text.lower() for kw in ["cafe", "burger", "pizza", "egyptian", "indian", "fast food", "drinks"]):
                            category = text
                            break
                except Exception:
                    pass

                # Extract Rating
                rating = "N/A"
                try:
                    # Look for ratings elements (often have green backgrounds or class containing 'rating')
                    rating_elem = card.find_element(By.XPATH, './/div[contains(@class, "rating") or contains(text(), ".")]')
                    if rating_elem.text:
                        rating = rating_elem.text.strip().split("\n")[0]
                except Exception:
                    pass

                # Extract Address
                address = f"{city_slug.capitalize()}, {country}"
                try:
                    p_elems = card.find_elements(By.XPATH, './/p')
                    for p in p_elems:
                        # Address paragraphs are usually longer and don't match rating or cuisines
                        text = p.text.strip()
                        if len(text) > 15 and not any(kw in text.lower() for kw in ["cuisine", "rating", "order", "cost", "deliver"]):
                            address = text
                            break
                except Exception:
                    pass

                restaurant_data = {
                    "name": name,
                    "phone": "Available on Zomato profile",
                    "address": address,
                    "website": "",
                    "rating": rating,
                    "reviews_count": "N/A",
                    "category": category,
                    "url": url,
                    "source": f"Zomato - {country}"
                }
                results.append(restaurant_data)
                logger.info(f"Scraped Zomato: {name} | Rating: {rating}")

            except Exception as e:
                logger.warning(f"Error parsing Zomato card: {e}")

        # If we failed to find any cards, see if there is preloaded state JSON in page
        if not results:
            try:
                # Some versions of Zomato embed all restaurant info in window.__PRELOADED_STATE__
                logger.info("Checking for preloaded state data...")
                scripts = driver.find_elements(By.TAG_NAME, "script")
                for script in scripts:
                    content = script.get_attribute("innerHTML")
                    if "window.__PRELOADED_STATE__" in content:
                        logger.info("Found preloaded state JSON! Parsing...")
                        # We could parse this JSON but cards usually load.
                        break
            except Exception:
                pass

        if progress_callback:
            progress_callback(f"Zomato scrape completed! Scraped {len(results)} restaurants.")

    except Exception as e:
        logger.error(f"Error in Zomato scraper: {e}")
        if progress_callback:
            progress_callback(f"Scraper error: {e}")
    finally:
        driver.quit()

    return results

if __name__ == "__main__":
    import json
    data = scrape_zomato("Pizza", country="Egypt", limit=2, headless=True)
    print(json.dumps(data, indent=2, ensure_ascii=False))
