import time
import unittest
import os
import socket
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

BASE = "http://localhost:5173"


class AcceptanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        chrome_options = Options()
        chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--window-size=1920,1080")  # Set desktop size to show navbar
        
        # --- THIS IS THE FIX ---
        # Start a local Chrome driver instead of connecting to a remote one
        from selenium.webdriver.chrome.service import Service as ChromeService
        from webdriver_manager.chrome import ChromeDriverManager
        
        # webdriver-manager will automatically download the correct driver for the Chrome we installed
        service = ChromeService(ChromeDriverManager().install())
        cls.driver = webdriver.Chrome(service=service, options=chrome_options)
        # --- END FIX ---
        
        cls.driver.implicitly_wait(10)
        cls.base_url = BASE

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, 'driver'):
            cls.driver.quit()

    def setUp(self):
        time.sleep(1)

    def test_01_homepage_loads(self):
        self.driver.get(self.base_url + "/")
        self.assertIn("SnackTruth", self.driver.title)

    def test_02_navbar_links(self):
        self.driver.get(self.base_url + "/")
        for text in ["Foods", "Brands", "Ingredients", "About"]:
            link = self.driver.find_element(By.LINK_TEXT, text)
            link.click()
            time.sleep(0.2)
            self.assertIn(text, self.driver.find_element(By.TAG_NAME, "h1").text)

    def test_03_foods_shows_total(self):
        self.driver.get(self.base_url + "/foods")
        time.sleep(0.6)
        self.assertIn('Foods', self.driver.page_source)
        self.assertIn('Total Number of Instances', self.driver.page_source)

    def test_04_food_instance_navigation(self):
        self.driver.get(self.base_url + "/foods")
        wait = WebDriverWait(self.driver, 10)
        first = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "a[href*='/foods/']")))
        first.click()
        time.sleep(0.6)
        self.assertIn('/foods/', self.driver.current_url)

    def test_05_related_links(self):
        self.driver.get(self.base_url + "/foods/1")
        time.sleep(0.3)
        related = self.driver.find_elements(By.CSS_SELECTOR, "a[href^='/ingredients/'], a[href^='/brands/']")
        if related:
            related[0].click()
            time.sleep(0.2)
            self.assertTrue('/ingredients/' in self.driver.current_url or '/brands/' in self.driver.current_url)

    def test_06_footer(self):
        self.driver.get(self.base_url + "/")
        footer = self.driver.find_element(By.TAG_NAME, 'footer')
        self.assertIn('SnackTruth', footer.text)

    def test_07_search_sort_placeholder(self):
        self.driver.get(self.base_url + "/foods")
        inputs = self.driver.find_elements(By.CSS_SELECTOR, 'input[placeholder="Search foods..."]')
        self.assertGreaterEqual(len(inputs), 1)
        self.assertTrue(inputs[0].is_displayed())

    def test_08_brands_total(self):
        self.driver.get(self.base_url + "/brands")
        self.assertIn('Brands', self.driver.page_source)
        self.assertIn('Total Number of Instances', self.driver.page_source)

    def test_09_back_button(self):
        self.driver.get(self.base_url + "/foods")
        
        # Wait up to 10 seconds for the first food link to appear
        wait = WebDriverWait(self.driver, 10)
        first_food_link = wait.until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "a[href^='/foods/']"))
        )
        
        first_food_link.click()
        
        # Wait for the URL to change to the instance page
        wait.until(EC.url_contains('/foods/'))
        
        self.driver.back()
        
        # Wait for the URL to go back to the list page
        wait.until(EC.url_to_be(self.base_url + '/foods'))
        
        self.assertEqual(self.driver.current_url, self.base_url + '/foods')

    def test_10_about_members(self):
        self.driver.get(self.base_url + "/about")
        self.assertTrue(any(name in self.driver.page_source for name in ["Fabian", "Sara", "Leul", "Kylee", "Sehej"]))

if __name__ == "__main__":
    unittest.main()