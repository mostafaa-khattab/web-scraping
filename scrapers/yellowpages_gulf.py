import time
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from scrapers import get_chrome_driver

logger = logging.getLogger("yellowpages_gulf_scraper")

def scrape_yellowpages_gulf(query, country="Saudi Arabia", limit=10, progress_callback=None):
    """
    Scrapes business listings from Gulf Yellow Pages (gulfyp.com) for a given country and query.
    Target countries: Saudi Arabia, UAE, Kuwait.
    """
    logger.info(f"Starting Gulf Yellow Pages scrape for: '{query}' in '{country}' (limit={limit})")
    if progress_callback:
        progress_callback(f"Starting Gulf Yellow Pages scrape for '{query}' in {country}...")

    driver = get_chrome_driver(headless=True)
    results = []

    # Map country name to search optimization keyword
    location_suffix = ""
    if country.lower() in ["saudi arabia", "saudi", "السعودية"]:
        location_suffix = "Saudi Arabia"
    elif country.lower() in ["uae", "united arab emirates", "dubai", "الامارات"]:
        location_suffix = "UAE"
    elif country.lower() in ["kuwait", "الكويت"]:
        location_suffix = "Kuwait"
    else:
        location_suffix = country

    full_query = f"{query} {location_suffix}"

    try:
        # Load GulfYP homepage
        driver.get("https://www.gulfyp.com")
        time.sleep(4)

        if progress_callback:
            progress_callback("GulfYP loaded. Typing query...")

        # Find search bar
        search_input = None
        for selector in ['input[name="q"]', 'input#q', 'input[placeholder*="Search"]', 'input[type="text"]']:
            try:
                search_input = driver.find_element(By.CSS_SELECTOR, selector)
                if search_input:
                    break
            except Exception:
                continue

        if not search_input:
            logger.warning("Could not find search input. Navigating to search URL directly...")
            search_url = f"https://www.gulfyp.com/search?q={full_query.replace(' ', '+')}"
            driver.get(search_url)
            time.sleep(4)
        else:
            search_input.clear()
            search_input.send_keys(full_query)
            search_input.send_keys(Keys.ENTER)
            time.sleep(4)

        # Parse listings
        page_number = 1
        max_pages = 5

        while len(results) < limit and page_number <= max_pages:
            if progress_callback:
                progress_callback(f"Parsing page {page_number}...")

            # Extract list cards
            # Check common classes for cards in directory websites
            cards = []
            for selector in ['div.company', 'div.item', 'div.record', 'div.card', 'div.list-item']:
                cards = driver.find_elements(By.CSS_SELECTOR, selector)
                if cards:
                    break

            if not cards:
                # Fallback: find standard block layouts or company links
                cards = driver.find_elements(By.XPATH, '//div[contains(@class, "row") and .//a[contains(@href, "/company/")]]')
                if not cards:
                    cards = driver.find_elements(By.XPATH, '//div[.//a[contains(@href, "/profile/")]]')

            logger.info(f"Page {page_number}: Found {len(cards)} listings.")

            if not cards:
                # Fallback: Extract all links that contain company/profile directly
                company_links = driver.find_elements(By.XPATH, '//a[contains(@href, "/company/") or contains(@href, "/profile/")]')
                for link in company_links:
                    if len(results) >= limit:
                        break
                    name = link.text.strip()
                    url = link.get_attribute("href")
                    if name and url and not any(r['url'] == url for r in results):
                        results.append({
                            "name": name,
                            "phone": "Click View Details",
                            "address": country,
                            "website": "",
                            "rating": "N/A",
                            "reviews_count": "0",
                            "category": "Directory Listing",
                            "url": url,
                            "source": f"GulfYP - {country}"
                        })
            else:
                for card in cards:
                    if len(results) >= limit:
                        break

                    try:
                        # Extract Name & URL
                        name = ""
                        url = ""
                        try:
                            # Try finding company profile link
                            link_elem = card.find_element(By.XPATH, './/a[contains(@href, "/company/") or contains(@href, "/profile/")]')
                            name = link_elem.text.strip()
                            url = link_elem.get_attribute("href")
                        except Exception:
                            # Try general heading link
                            try:
                                link_elem = card.find_element(By.XPATH, './/h2//a or .//h3//a or .//a')
                                name = link_elem.text.strip()
                                url = link_elem.get_attribute("href")
                            except Exception:
                                continue

                        if not name:
                            continue

                        # Avoid duplicates
                        if any(r['name'].lower() == name.lower() for r in results):
                            continue

                        # Extract Address
                        address = ""
                        for addr_xpath in ['.//span[contains(@class, "address")]', './/div[contains(@class, "address")]', './/p[contains(@class, "address")]', './/span[contains(@class, "location")]']:
                            try:
                                addr_elem = card.find_element(By.XPATH, addr_xpath)
                                if addr_elem.text:
                                    address = addr_elem.text.strip()
                                    break
                            except Exception:
                                continue

                        if not address:
                            address = country

                        # Extract Category
                        category = "Business"
                        for cat_xpath in ['.//a[contains(@href, "/category/")]', './/span[contains(@class, "category")]', './/div[contains(@class, "category")]']:
                            try:
                                cat_elem = card.find_element(By.XPATH, cat_xpath)
                                if cat_elem.text:
                                    category = cat_elem.text.strip()
                                    break
                            except Exception:
                                continue

                        # Extract Phone Number
                        phone = ""
                        for phone_xpath in [
                            './/a[contains(@href, "tel:")]',
                            './/span[contains(@class, "phone")]',
                            './/div[contains(@class, "phone")]',
                            './/button[contains(@class, "phone")]'
                        ]:
                            try:
                                phone_elem = card.find_element(By.XPATH, phone_xpath)
                                href = phone_elem.get_attribute("href")
                                if href and "tel:" in href:
                                    phone = href.replace("tel:", "").strip()
                                    break
                                elif phone_elem.text:
                                    phone = phone_elem.text.strip()
                                    break
                            except Exception:
                                continue

                        business_data = {
                            "name": name,
                            "phone": phone if phone else "See details",
                            "address": address,
                            "website": "",
                            "rating": "N/A",
                            "reviews_count": "0",
                            "category": category,
                            "url": url,
                            "source": f"GulfYP - {country}"
                        }
                        results.append(business_data)
                        logger.info(f"Scraped GulfYP: {name} | Phone: {phone}")

                    except Exception as e:
                        logger.warning(f"Error parsing GulfYP item: {e}")

            # Pagination
            if len(results) >= limit:
                break

            page_number += 1
            try:
                # Find Next Page link/button
                next_btn = driver.find_element(By.XPATH, '//a[contains(@class, "next") or contains(text(), "Next") or contains(text(), ">")]')
                if next_btn:
                    driver.execute_script("arguments[0].click();", next_btn)
                    time.sleep(4)
                else:
                    break
            except Exception:
                # Navigate to incremental page URL if possible
                try:
                    search_url = f"https://www.gulfyp.com/search?q={full_query.replace(' ', '+')}&page={page_number}"
                    driver.get(search_url)
                    time.sleep(4)
                except Exception:
                    break

        if progress_callback:
            progress_callback(f"Gulf Yellow Pages completed! Scraped {len(results)} businesses.")

    except Exception as e:
        logger.error(f"Error in Gulf Yellow Pages scraper: {e}")
        if progress_callback:
            progress_callback(f"Scraper error: {e}")
    finally:
        driver.quit()

    return results

if __name__ == "__main__":
    import json
    data = scrape_yellowpages_gulf("Dentist", country="Saudi Arabia", limit=2)
    print(json.dumps(data, indent=2, ensure_ascii=False))
