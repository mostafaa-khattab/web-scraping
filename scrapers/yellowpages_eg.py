import time
import logging
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from scrapers import get_chrome_driver

logger = logging.getLogger("yellowpages_eg_scraper")

def scrape_yellowpages_eg(query, limit=10, progress_callback=None):
    """
    Scrapes business listings from Yellow Pages Egypt (yellowpages.com.eg).
    """
    logger.info(f"Starting Yellow Pages Egypt scrape for: '{query}' (limit={limit})")
    if progress_callback:
        progress_callback(f"Starting Egypt Yellow Pages scrape for '{query}'...")

    driver = get_chrome_driver(headless=True)
    results = []

    try:
        # Navigate to home search page
        driver.get("https://yellowpages.com.eg/en")
        time.sleep(4)

        if progress_callback:
            progress_callback("Successfully loaded site. Performing search query...")

        # Find search keyword input field (common IDs: what, keyword, search-keyword)
        search_input = None
        for selector in ['input#what', 'input[name="keyword"]', 'input[placeholder*="search"]', 'input[type="text"]']:
            try:
                search_input = driver.find_element(By.CSS_SELECTOR, selector)
                if search_input:
                    break
            except Exception:
                continue

        if not search_input:
            logger.warning("Could not find search input. Navigating to search URL directly...")
            search_url = f"https://yellowpages.com.eg/en/search/{query.replace(' ', '-')}"
            driver.get(search_url)
            time.sleep(4)
        else:
            search_input.clear()
            search_input.send_keys(query)
            search_input.send_keys(Keys.ENTER)
            time.sleep(4)

        # Start parsing pages
        page_number = 1
        max_pages = 5
        
        while len(results) < limit and page_number <= max_pages:
            if progress_callback:
                progress_callback(f"Parsing search results page {page_number}...")

            # Collect company cards
            # We look for containers containing profile links or typical listing patterns
            cards = []
            
            # Let's find all profile anchors first, which lead to companies
            profile_links = driver.find_elements(By.XPATH, '//a[contains(@href, "/profile/")]')
            
            # Group items by company listing containers
            # Common container classes on YellowPages Egypt: .search-result-item, .item-container, .company-box
            containers = []
            for selector in ['div.search-result-item', 'div.item-row', 'div.company-box', 'div.record-card', 'div.company-card']:
                containers = driver.find_elements(By.CSS_SELECTOR, selector)
                if containers:
                    break
                    
            if not containers:
                # Fallback: Treat every profile link's ancestor or a card containing it as a record
                # We can group elements containing profile links
                containers = driver.find_elements(By.XPATH, '//div[contains(@class, "row") and .//a[contains(@href, "/profile/")]]')

            logger.info(f"Page {page_number}: Found {len(containers)} listing containers.")

            if not containers and len(profile_links) > 0:
                # If no containers are found but profile links exist, parse links directly
                logger.info("Parsing profile links directly...")
                for link in profile_links:
                    if len(results) >= limit:
                        break
                    
                    name = link.text.strip()
                    url = link.get_attribute("href")
                    if name and url and not any(r['url'] == url for r in results):
                        results.append({
                            "name": name,
                            "phone": "Click View Details",
                            "address": "Egypt",
                            "website": "",
                            "rating": "N/A",
                            "reviews_count": "0",
                            "category": "Directory Listing",
                            "url": url,
                            "source": "Yellow Pages Egypt"
                        })
            else:
                for container in containers:
                    if len(results) >= limit:
                        break

                    try:
                        # Extract Name & URL
                        name = ""
                        url = ""
                        try:
                            name_elem = container.find_element(By.XPATH, './/a[contains(@href, "/profile/")]')
                            name = name_elem.text.strip()
                            url = name_elem.get_attribute("href")
                        except Exception:
                            continue

                        if not name:
                            continue

                        # Avoid duplicates
                        if any(r['name'].lower() == name.lower() for r in results):
                            continue

                        # Extract Address
                        address = ""
                        for addr_xpath in ['.//span[contains(@class, "address")]', './/div[contains(@class, "address")]', './/p[contains(@class, "address")]', './/i[contains(@class, "map")]/following-sibling::span']:
                            try:
                                addr_elem = container.find_element(By.XPATH, addr_xpath)
                                if addr_elem.text:
                                    address = addr_elem.text.strip()
                                    break
                            except Exception:
                                continue

                        if not address:
                            address = "Egypt"

                        # Extract Category
                        category = "Business"
                        for cat_xpath in ['.//a[contains(@href, "/category/")]', './/span[contains(@class, "category")]', './/div[contains(@class, "category")]']:
                            try:
                                cat_elem = container.find_element(By.XPATH, cat_xpath)
                                if cat_elem.text:
                                    category = cat_elem.text.strip()
                                    break
                            except Exception:
                                continue

                        # Extract Phone Number (Often dynamic, might require clicking a button or hovering)
                        phone = ""
                        for phone_xpath in [
                            './/a[contains(@href, "tel:")]',
                            './/span[contains(@class, "phone")]',
                            './/div[contains(@class, "phone")]',
                            './/button[contains(@class, "phone")]'
                        ]:
                            try:
                                phone_elem = container.find_element(By.XPATH, phone_xpath)
                                href = phone_elem.get_attribute("href")
                                if href and "tel:" in href:
                                    phone = href.replace("tel:", "").strip()
                                    break
                                elif phone_elem.text:
                                    phone = phone_elem.text.strip()
                                    break
                            except Exception:
                                continue

                        # If phone is still empty, look for phone reveal buttons
                        if not phone:
                            try:
                                reveal_btn = container.find_element(By.XPATH, './/button[contains(text(), "Phone") or contains(@class, "phone") or contains(@class, "call")]')
                                if reveal_btn:
                                    driver.execute_script("arguments[0].click();", reveal_btn)
                                    time.sleep(1)
                                    # Try extracting again
                                    phone_elem = container.find_element(By.XPATH, './/a[contains(@href, "tel:")]')
                                    phone = phone_elem.get_attribute("href").replace("tel:", "").strip()
                            except Exception:
                                pass

                        business_data = {
                            "name": name,
                            "phone": phone if phone else "Contact details on profile",
                            "address": address,
                            "website": "",
                            "rating": "N/A",
                            "reviews_count": "0",
                            "category": category,
                            "url": url,
                            "source": "Yellow Pages Egypt"
                        }
                        results.append(business_data)
                        logger.info(f"Scraped Egypt YP: {name} | Phone: {phone}")

                    except Exception as e:
                        logger.warning(f"Error parsing Egypt YP container item: {e}")

            # Handle Pagination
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
                # Fallback: Navigate to incremental search URL if possible
                try:
                    search_url = f"https://yellowpages.com.eg/en/search/{query.replace(' ', '-')}/p{page_number}"
                    driver.get(search_url)
                    time.sleep(4)
                except Exception:
                    break

        if progress_callback:
            progress_callback(f"Egypt Yellow Pages completed! Scraped {len(results)} businesses.")

    except Exception as e:
        logger.error(f"Error in Egypt Yellow Pages scraper: {e}")
        if progress_callback:
            progress_callback(f"Scraper error: {e}")
    finally:
        driver.quit()

    return results

if __name__ == "__main__":
    import json
    data = scrape_yellowpages_eg("Dental Clinic Cairo", limit=2)
    print(json.dumps(data, indent=2, ensure_ascii=False))
