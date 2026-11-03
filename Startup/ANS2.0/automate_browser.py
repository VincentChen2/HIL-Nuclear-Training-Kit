import time
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.firefox.options import Options

URL = "https://asherah.anshar.world/"

def main():
    print("Launching Firefox for Admin view...")
    options = Options()
    # options.add_argument("--headless") # Uncomment if you don't want to see the browser
    driver = webdriver.Firefox(options=options)
    
    try:
        # --- ADMIN VIEW ---
        driver.get(URL)
        time.sleep(2) # Wait for page to load

        # NOTE: You will need to find the exact HTML IDs/Names for these fields
        # by right-clicking the login box and choosing "Inspect Element".
        # I am using generic placeholders here.
        driver.find_element(By.NAME, "email").send_keys("admin@anshar.world")
        driver.find_element(By.NAME, "password").send_keys("password123")
        driver.find_element(By.XPATH, "//button[@type='submit']").click()
        
        print("Admin logged in. Waiting for dashboard...")
        time.sleep(5) # Wait for redirect/login to finish

        # Click the "start csoc" button
        # We use XPATH to find a button containing the text "start csoc"
        start_csoc_btn = driver.find_element(By.XPATH, "//button[contains(text(), 'start csoc')]")
        start_csoc_btn.click()
        print("Clicked 'Start CSOC'.")
        time.sleep(2)

        # --- STUDENT VIEW (Private Window) ---
        # Selenium creates a new browser instance with a clean profile
        print("Opening Student view in a new private window...")
        student_options = Options()
        student_options.add_argument("-private") 
        student_driver = webdriver.Firefox(options=student_options)
        
        student_driver.get(URL)
        time.sleep(2)
        
        student_driver.find_element(By.NAME, "email").send_keys("station01@anshar.world")
        student_driver.find_element(By.NAME, "password").send_keys("Password123")
        student_driver.find_element(By.XPATH, "//button[@type='submit']").click()
        
        print("Student logged in. You can take over from here!")
        
        # Keep the script running so the browsers stay open
        input("Press Enter to close browsers and exit...")

    except Exception as e:
        print(f"Error during automation: {e}")
    finally:
        driver.quit()
        try:
            student_driver.quit()
        except:
            pass

if __name__ == "__main__":
    main()