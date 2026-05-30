import time
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from scrapers import get_chrome_driver

logger = logging.getLogger("google_maps_scraper")

def scrape_google_maps(query, limit=10, progress_callback=None):
    """
    Scrapes business listings from Google Maps for a given query.
    Extracts: Name, Phone, Address, Website, Rating, Reviews, URL, Category.
    """
    logger.info(f"Starting Google Maps scrape for query: '{query}' (limit={limit})")
    if progress_callback:
        progress_callback(f"Starting Google Maps scrape for '{query}'...")

    driver = get_chrome_driver(headless=True)
    results = []

    try:
        # 1. Search Google Maps
        search_url = f"https://www.google.com/maps/search/{query.replace(' ', '+')}"
        driver.get(search_url)
        time.sleep(3)  # Wait for initial page load

        # 2. Scroll the sidebar to load listings
        scroll_attempts = 0
        max_scroll_attempts = 30
        place_urls = set()

        if progress_callback:
            progress_callback("Locating search results sidebar and loading businesses...")

        # Find the feed container (search list sidebar)
        feed_container = None
        for selector in ['div[role="feed"]', 'div.m6QErb[aria-label*="Results for"]', 'div.m6QErb']:
            try:
                feed_container = driver.find_element(By.CSS_SELECTOR, selector)
                if feed_container:
                    break
            except Exception:
                continue

        if not feed_container:
            logger.warning("Could not find results sidebar. Waiting a bit more...")
            time.sleep(3)
            try:
                feed_container = driver.find_element(By.XPATH, '//div[@role="feed"]')
            except Exception:
                pass

        # Scroll the container to collect links
        while len(place_urls) < limit and scroll_attempts < max_scroll_attempts:
            if feed_container:
                driver.execute_script("arguments[0].scrollTo(0, arguments[0].scrollHeight);", feed_container)
            else:
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")

            time.sleep(2)
            scroll_attempts += 1

            # Extract URLs that match google.com/maps/place/
            links = driver.find_elements(By.XPATH, '//a[contains(@href, "/maps/place/")]')
            new_links = 0
            for link in links:
                href = link.get_attribute("href")
                if href and href not in place_urls:
                    place_urls.add(href)
                    new_links += 1

            logger.info(f"Scroll {scroll_attempts}: Collected {len(place_urls)} business URLs.")
            if progress_callback:
                progress_callback(f"Loading results... Found {len(place_urls)} business links so far.")

            # Break if we reached the bottom of the list
            try:
                end_text = driver.find_element(By.XPATH, '//*[contains(text(), "You\'ve reached the end of the list")]')
                if end_text:
                    logger.info("Reached the end of the list.")
                    break
            except Exception:
                pass

            # If no new links are found after several scrolls, break
            if new_links == 0 and scroll_attempts > 10:
                break

        place_urls = list(place_urls)[:limit]
        logger.info(f"Total business links to scrape: {len(place_urls)}")
        if progress_callback:
            progress_callback(f"Collected {len(place_urls)} businesses. Starting details extraction...")

        # 3. Extract details from each place URL
        for idx, url in enumerate(place_urls):
            if progress_callback:
                progress_callback(f"Scraping business {idx + 1}/{len(place_urls)}: Parsing details...")
            
            try:
                driver.get(url)
                time.sleep(2)  # Allow page details to load

                # Extract Name (h1 is highly reliable)
                name = ""
                try:
                    name_elem = WebDriverWait(driver, 5).until(
                        EC.presence_of_element_located((By.XPATH, '//h1'))
                    )
                    name = name_elem.text
                except Exception:
                    # Fallback to current tab title minus Google Maps
                    name = driver.title.split(" - Google Maps")[0]

                if not name:
                    logger.warning(f"Could not extract name for URL: {url}. Skipping.")
                    continue

                logger.info(f"Parsing: {name}")

                # Extract Rating and Reviews Count
                rating = ""
                reviews_count = ""
                try:
                    # Look for rating element (e.g. 4.5)
                    rating_elem = driver.find_element(By.XPATH, '//div[@class="F7nice "]/span/span[@aria-hidden="true"]')
                    rating = rating_elem.text
                except Exception:
                    pass

                try:
                    # Look for reviews count (e.g. 120 reviews)
                    reviews_elem = driver.find_element(By.XPATH, '//div[@class="F7nice "]/span[2]/span/span')
                    reviews_count = reviews_elem.text.replace("(", "").replace(")", "").strip()
                except Exception:
                    pass

                # Extract Category (Industry)
                category = ""
                for cat_xpath in [
                    '//button[@jsaction="pane.rating.category"]',
                    '//span[@class="fontBodyMedium"]//button',
                    '//div[@class="fontBodyMedium"]//span//button'
                ]:
                    try:
                        cat_elem = driver.find_element(By.XPATH, cat_xpath)
                        if cat_elem and cat_elem.text:
                            category = cat_elem.text
                            break
                    except Exception:
                        continue

                # Extract Address (data-item-id="address" is highly reliable)
                address = ""
                try:
                    addr_elem = driver.find_element(By.XPATH, '//button[@data-item-id="address"]')
                    address = addr_elem.get_attribute("aria-label").replace("Address: ", "").strip()
                except Exception:
                    try:
                        # Fallback text search
                        addr_elem = driver.find_element(By.XPATH, '//button[contains(@aria-label, "Address:")]')
                        address = addr_elem.get_attribute("aria-label").replace("Address: ", "").strip()
                    except Exception:
                        pass

                # Extract Phone (data-item-id^="phone:tel:" is highly reliable)
                phone = ""
                try:
                    phone_elem = driver.find_element(By.XPATH, '//button[contains(@data-item-id, "phone:tel:")]')
                    phone = phone_elem.get_attribute("aria-label").replace("Phone: ", "").strip()
                except Exception:
                    try:
                        # Fallback using tel link or regex matching
                        phone_elem = driver.find_element(By.XPATH, '//button[contains(@aria-label, "Phone:")]')
                        phone = phone_elem.get_attribute("aria-label").replace("Phone: ", "").strip()
                    except Exception:
                        pass

                # Extract Website (data-item-id="authority" is highly reliable)
                website = ""
                try:
                    web_elem = driver.find_element(By.XPATH, '//a[@data-item-id="authority"]')
                    website = web_elem.get_attribute("href")
                except Exception:
                    try:
                        web_elem = driver.find_element(By.XPATH, '//a[contains(@aria-label, "Website:")]')
                        website = web_elem.get_attribute("href")
                    except Exception:
                        pass

                business_data = {
                    "name": name,
                    "phone": phone,
                    "address": address,
                    "website": website,
                    "rating": rating,
                    "reviews_count": reviews_count,
                    "category": category,
                    "url": url,
                    "source": "Google Maps"
                }

                results.append(business_data)
                logger.info(f"Successfully scraped: {name} | Phone: {phone}")

            except Exception as e:
                logger.error(f"Error scraping details for URL {url}: {e}")

        if progress_callback:
            progress_callback(f"Google Maps scrape completed! Successfully scraped {len(results)} businesses.")

    except Exception as e:
        logger.error(f"Error in Google Maps scraper: {e}")
        if progress_callback:
            progress_callback(f"Scraper error: {e}")
    finally:
        driver.quit()

    return results

if __name__ == "__main__":
    # Test CLI execution
    import json
    data = scrape_google_maps("Dentist Cairo", limit=2)
    print(json.dumps(data, indent=2, ensure_ascii=False))
