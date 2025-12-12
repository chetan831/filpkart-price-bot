import time
import csv
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager

def init_driver(headless=False):
    options = Options()
    if headless:
        options.add_argument("--headless=new")
    # Recommended options to reduce bot detection and disable popups
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-extensions")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--start-maximized")
    # set a common user-agent (optional)
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                         "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36")
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=options)
    return driver

def close_login_popup(driver):
    # Flipkart often shows a login modal with a close button (button[text()="✕"] or CSS)
    try:
        wait = WebDriverWait(driver, 5)
        # Attempt common selectors for the close button
        close_btn = wait.until(EC.element_to_be_clickable(
            (By.CSS_SELECTOR, "button._2KpZ6l._2doB4z")))  # visible '✕' button
        close_btn.click()
        return True
    except Exception:
        # if not found, ignore
        return False

def scrape_first_product(search_query="laptop"):
    driver = init_driver(headless=False)
    wait = WebDriverWait(driver, 15)
    try:
        driver.get("https://www.flipkart.com")
        # close popup if present
        close_login_popup(driver)

        # Wait for search box and type query
        search_box = wait.until(EC.presence_of_element_located((By.NAME, "q")))
        search_box.clear()
        search_box.send_keys(search_query)
        search_box.send_keys(Keys.ENTER)

        # Wait for search results container to load
        # Flipkart sometimes shows product tiles with class "_1AtVbE"
        wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "div._1YokD2._3Mn1Gg")))

        time.sleep(1)  # small pause to let DOM stabilize

        # Locate the first product tile that has a title and price
        # Products often have tag: div[data-id] or div._13oc-S
        product_name = None
        product_price = None

        # Try a few strategies for the first product
        try:
            # Newer Flipkart layouts: product titles under "a" with class 's1Q9rs' or '_4rR01T'
            first_title = driver.find_element(By.CSS_SELECTOR, "div._4rR01T")
            product_name = first_title.text.strip()
        except NoSuchElementException:
            try:
                first_title = driver.find_element(By.CSS_SELECTOR, "a.s1Q9rs")
                product_name = first_title.get_attribute("title").strip()
            except NoSuchElementException:
                # fallback: pick first product card and find a child title
                cards = driver.find_elements(By.CSS_SELECTOR, "div._1AtVbE")
                for c in cards:
                    try:
                        title = c.find_element(By.CSS_SELECTOR, "div._4rR01T")
                        product_name = title.text.strip()
                        break
                    except NoSuchElementException:
                        continue

        # Price selectors: div._30jeq3 or div._25b18c
        try:
            price_elem = driver.find_element(By.CSS_SELECTOR, "div._30jeq3._1_WHN1")
            product_price = price_elem.text.strip()
        except NoSuchElementException:
            try:
                price_elem = driver.find_element(By.CSS_SELECTOR, "div._30jeq3")
                product_price = price_elem.text.strip()
            except NoSuchElementException:
                # fallback: look inside the same card as the title
                if product_name:
                    cards = driver.find_elements(By.CSS_SELECTOR, "div._1AtVbE")
                    for c in cards:
                        try:
                            title = c.find_element(By.CSS_SELECTOR, "div._4rR01T")
                            if product_name in title.text:
                                price_elem = c.find_element(By.CSS_SELECTOR, "div._30jeq3")
                                product_price = price_elem.text.strip()
                                break
                        except NoSuchElementException:
                            continue

        # Clean up price (remove currency symbol and commas) if needed
        if product_price:
            cleaned_price = product_price.replace("₹", "").replace(",", "").strip()
        else:
            cleaned_price = ""

        result = {
            "query": search_query,
            "product_name": product_name or "N/A",
            "product_price_raw": product_price or "N/A",
            "product_price_clean": cleaned_price or "N/A",
        }

        return result

    except TimeoutException as e:
        print("Timed out while loading Flipkart. Try increasing waits or check network.")
        return None
    finally:
        driver.quit()

def save_to_csv(data, filename="flipkart_products.csv"):
    headers = ["query", "product_name", "product_price_raw", "product_price_clean"]
    write_header = False
    try:
        # Check if file exists
        with open(filename, "r", newline="", encoding="utf-8") as f:
            pass
    except FileNotFoundError:
        write_header = True

    with open(filename, "a", newline="", encoding="utf-8") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=headers)
        if write_header:
            writer.writeheader()
        writer.writerow(data)
    print(f"Saved to {filename}")

if __name__ == "__main__":
    # change query here if you want
    query = "laptop"
    print(f"Scraping Flipkart for: {query}")
    data = scrape_first_product(search_query=query)
    if data:
        print("Result:", data)
        save_to_csv(data)
    else:
        print("No data returned.")