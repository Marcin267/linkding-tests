import pytest
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


@pytest.fixture(scope="session")
def base_url():
    return "http://localhost:9090"


@pytest.fixture
def driver():
    options = Options()
    options.add_argument("--window-size=1280,900")
    browser = webdriver.Chrome(options=options)
    browser.implicitly_wait(3)
    yield browser
    browser.quit()


@pytest.fixture
def logged_in_driver(driver, base_url):
    driver.get(f"{base_url}/login/")
    driver.find_element(By.ID, "id_username").send_keys("admin")
    driver.find_element(By.ID, "id_password").send_keys("TestPassword123!")
    driver.find_element(By.CSS_SELECTOR, "input[type='submit'], button[type='submit']").click()
    WebDriverWait(driver, 10).until(lambda d: d.current_url.rstrip("/").endswith("/bookmarks"))
    return driver


def get_api_token(driver, base_url):
    driver.get(f"{base_url}/settings/integrations")

    create_btn = WebDriverWait(driver, 10).until(
        EC.element_to_be_clickable((By.CSS_SELECTOR, "a[href='/settings/integrations/create-api-token']"))
    )
    create_btn.click()

    modal_form = WebDriverWait(driver, 10).until(
        EC.visibility_of_element_located((By.CSS_SELECTOR, "#api-modal form"))
    )
    name_inputs = modal_form.find_elements(By.CSS_SELECTOR, "input[type='text']")
    if name_inputs and not (name_inputs[0].get_attribute("value") or "").strip():
        name_inputs[0].send_keys("Pytest API Token")

    modal_form.find_element(By.CSS_SELECTOR, "button[type='submit'], input[type='submit']").click()

    token_input = WebDriverWait(driver, 10).until(
        EC.presence_of_element_located((By.ID, "new-token-key"))
    )
    token = (token_input.get_attribute("value") or "").strip()
    if not token:
        raise RuntimeError("Nie udało się odczytać wygenerowanego tokenu API.")
    return token


@pytest.fixture(scope="session")
def api_token(base_url):
    options = Options()
    options.add_argument("--headless=new")
    browser = webdriver.Chrome(options=options)
    try:
        browser.get(f"{base_url}/login/")
        browser.find_element(By.ID, "id_username").send_keys("admin")
        browser.find_element(By.ID, "id_password").send_keys("TestPassword123!")
        browser.find_element(By.CSS_SELECTOR, "input[type='submit'], button[type='submit']").click()
        WebDriverWait(browser, 10).until(lambda d: d.current_url.rstrip("/").endswith("/bookmarks"))
        return get_api_token(browser, base_url)
    finally:
        browser.quit()
