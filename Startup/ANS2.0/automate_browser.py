"""
Automate the ANS 2.0 Web GUI login sequence.

Launches Firefox using Selenium to automatically log in to the Admin view,
start the CSOC, and then open a private window to log in to the Student view.
"""

from __future__ import annotations

import os
import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import WebDriverException

# Force Selenium Manager to ignore the snap geckodriver if it's broken
os.environ["SE_SKIP_DRIVER_IN_PATH"] = "true"

URL = "https://asherah.anshar.world/"
ADMIN_EMAIL = "admin@anshar.world"
ADMIN_PASS = "password123"
STUDENT_EMAIL = "station01@anshar.world"
STUDENT_PASS = "Password123"

# The path to the actual Firefox executable inside the Snap package
FIREFOX_BINARY = "/snap/firefox/current/usr/lib/firefox/firefox"


def create_driver(private_mode: bool = False) -> webdriver.Firefox:
    """
    Create and configure a Firefox WebDriver instance.

    Args:
        private_mode: If True, launches Firefox in a private browsing window.

    Returns:
        A configured Firefox WebDriver instance.
    """
    options = Options()
    options.binary_location = FIREFOX_BINARY
    
    # Tells Selenium to ignore self-signed SSL certificates
    options.accept_insecure_certs = True
    
    if private_mode:
        options.add_argument("-private")
        
    return webdriver.Firefox(options=options)


def navigate_with_retry(driver: webdriver.Firefox, url: str, max_retries: int = 24, delay: int = 5) -> None:
    """
    Attempt to navigate to a URL, retrying if the server is not ready yet.

    Args:
        driver: The active WebDriver instance.
        url: The URL to navigate to.
        max_retries: Number of times to try before giving up.
        delay: Seconds to wait between retries.
        
    Raises:
        TimeoutError: If the page cannot be loaded after max_retries.
    """
    print(f"Navigating to {url}...")
    for attempt in range(1, max_retries + 1):
        try:
            driver.get(url)
            
            # Check the actual page text for Firefox's connection reset error
            page_text = driver.page_source.lower()
            if "pr_connect_reset_error" in page_text or "the connection was reset" in page_text or "unable to connect" in page_text:
                raise WebDriverException("Reached connection error page")
                
            print("Page loaded successfully!")
            return
        except WebDriverException:
            if attempt == max_retries:
                raise TimeoutError(f"Could not connect to {url} after {max_retries} attempts.")
            print(f"  [Attempt {attempt}/{max_retries}] Server not ready. Retrying in {delay}s...")
            time.sleep(delay)


def login(driver: webdriver.Firefox, email: str, password: str) -> None:
    """
    Fill out and submit the login form.

    Args:
        driver: The active WebDriver instance.
        email: The email address to log in with.
        password: The password to log in with.
    """
    print(f"Logging in as {email}...")
    wait = WebDriverWait(driver, 15)
    
    # NOTE: If these fail, right-click the input box in Firefox, click "Inspect",
    # and change By.NAME to By.ID or By.XPATH based on the HTML.
    email_field = wait.until(EC.presence_of_element_located((By.NAME, "email")))
    email_field.clear()
    email_field.send_keys(email)
    
    password_field = driver.find_element(By.NAME, "password")
    password_field.clear()
    password_field.send_keys(password)
    
    submit_btn = driver.find_element(By.XPATH, "//button[@type='submit']")
    submit_btn.click()


def main() -> None:
    """
    Main execution function to run the browser automation.
    """
    print("Launching Firefox for Admin view...")
    admin_driver = None
    student_driver = None
    
    try:
        # --- ADMIN VIEW ---
        admin_driver = create_driver(private_mode=False)
        
        # Wait for the server to finish spinning up
        navigate_with_retry(admin_driver, URL)
        
        login(admin_driver, ADMIN_EMAIL, ADMIN_PASS)
        
        print("Admin logged in. Waiting for dashboard to load...")
        wait = WebDriverWait(admin_driver, 20)
        
        # Wait for the 'start csoc' button to be clickable, then click it
        start_csoc_btn = wait.until(EC.element_to_be_clickable(
            (By.XPATH, "//button[contains(translate(text(), 'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'abcdefghijklmnopqrstuvwxyz'), 'start csoc')]")
        ))
        start_csoc_btn.click()
        print("Clicked 'Start CSOC'.")
        
        # Give the server a moment to process the start command
        time.sleep(3)

        # --- STUDENT VIEW ---
        print("Opening Student view in a new private window...")
        student_driver = create_driver(private_mode=True)
        
        navigate_with_retry(student_driver, URL)
        
        login(student_driver, STUDENT_EMAIL, STUDENT_PASS)
        
        print("\nStudent logged in. You can take over from here!")
        
        # Keep the script running so the browsers stay open
        input("Press Enter in this terminal to close browsers and exit...")

    except Exception as e:
        print(f"\nError during automation: {e}")
        print("The script encountered an error. Check the browser window to see where it got stuck.")
        input("Press Enter to close browsers...")
        
    finally:
        if admin_driver:
            admin_driver.quit()
        if student_driver:
            admin_driver.quit()
        print("Browsers closed.")


if __name__ == "__main__":
    main()