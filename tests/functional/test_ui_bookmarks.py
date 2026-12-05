import json
import urllib.parse
import urllib.request
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from tests.conftest import get_api_token


def _create_bookmark_via_api(
    base_url: str,
    token: str,
    url: str,
    title: str,
    description: str = "",
    tag_names: list[str] | None = None,
    is_archived: bool = False,
    unread: bool = False,
) -> dict:
    payload = json.dumps(
        {
            "url": url,
            "title": title,
            "description": description,
            "tag_names": tag_names or [],
            "is_archived": is_archived,
            "unread": unread,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/api/bookmarks/",
        data=payload,
        headers={
            "Authorization": f"Token {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _delete_bookmark_by_id(base_url: str, token: str, bookmark_id: int) -> None:
    req = urllib.request.Request(
        f"{base_url}/api/bookmarks/{bookmark_id}/",
        headers={"Authorization": f"Token {token}"},
        method="DELETE",
    )
    try:
        urllib.request.urlopen(req, timeout=10).close()
    except Exception:
        pass


def _delete_bookmark_by_url(base_url: str, token: str, target_url: str) -> None:
    query = urllib.parse.urlencode({"q": target_url})
    req = urllib.request.Request(
        f"{base_url}/api/bookmarks/?{query}",
        headers={"Authorization": f"Token {token}"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    for item in data.get("results", []):
        if item.get("url", "").rstrip("/") == target_url.rstrip("/"):
            _delete_bookmark_by_id(base_url, token, item["id"])


def test_tc_f_01_add_bookmark_auto_metadata(logged_in_driver, base_url, api_token):
    """TC-F-01: Dodanie nowej zakładki z automatycznym pobraniem tytułu i opisu."""
    target_url = "https://example.com"
    _delete_bookmark_by_url(base_url, api_token, target_url)

    driver = logged_in_driver
    try:
        driver.get(f"{base_url}/bookmarks/new")
        driver.find_element(By.ID, "id_url").send_keys(target_url)

        WebDriverWait(driver, 10).until(
            lambda d: d.find_element(By.ID, "id_title").get_attribute("value").strip() != ""
        )

        driver.find_element(By.CSS_SELECTOR, "input[type='submit'][value='Save']").click()
        WebDriverWait(driver, 15).until(lambda d: d.current_url.rstrip("/").endswith("/bookmarks"))
        assert "Example Domain" in driver.page_source
    finally:
        _delete_bookmark_by_url(base_url, api_token, target_url)


def test_tc_f_02_search_by_tag(logged_in_driver, base_url, api_token):
    """TC-F-02: Wyszukiwanie zakładek po tagu #python."""
    target_url = "https://www.python.org"
    _delete_bookmark_by_url(base_url, api_token, target_url)

    driver = logged_in_driver
    try:
        driver.get(f"{base_url}/bookmarks/new")
        driver.find_element(By.ID, "id_url").send_keys(target_url)
        driver.find_element(By.ID, "id_title").send_keys("Python Official")
        driver.find_element(By.ID, "id_tag_string").send_keys("python")
        driver.find_element(By.CSS_SELECTOR, "input[type='submit'][value='Save']").click()

        WebDriverWait(driver, 15).until(lambda d: d.current_url.rstrip("/").endswith("/bookmarks"))

        search_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input[name='q']"))
        )
        search_input.clear()
        search_input.send_keys("#python")
        search_input.send_keys(Keys.RETURN)

        WebDriverWait(driver, 10).until(EC.url_contains("q="))
        assert "Python Official" in driver.page_source
    finally:
        _delete_bookmark_by_url(base_url, api_token, target_url)


def test_tc_f_03_edit_bookmark(logged_in_driver, base_url, api_token):
    """TC-F-03: Edycja tytułu i opisu istniejącej zakładki w formularzu UI."""
    created = _create_bookmark_via_api(
        base_url,
        api_token,
        url="https://example.org/tc-f-03",
        title="Original Title TC-F-03",
        description="Original description",
    )
    bookmark_id = created["id"]
    driver = logged_in_driver

    try:
        driver.get(f"{base_url}/bookmarks?q=Original+Title+TC-F-03")
        edit_link = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, f"a[href^='/bookmarks/{bookmark_id}/edit']"))
        )
        edit_link.click()

        title_input = WebDriverWait(driver, 10).until(EC.visibility_of_element_located((By.ID, "id_title")))
        title_input.clear()
        title_input.send_keys("Edited Title TC-F-03")

        desc_input = driver.find_element(By.ID, "id_description")
        desc_input.clear()
        desc_input.send_keys("Updated description via Selenium")

        driver.find_element(By.CSS_SELECTOR, "input[type='submit'][value='Save']").click()
        WebDriverWait(driver, 10).until(lambda d: "/edit" not in d.current_url)

        driver.get(f"{base_url}/bookmarks?q=Edited+Title+TC-F-03")
        assert "Edited Title TC-F-03" in driver.page_source
        assert "Updated description via Selenium" in driver.page_source
    finally:
        _delete_bookmark_by_id(base_url, api_token, bookmark_id)


def test_tc_f_04_archive_bookmark(logged_in_driver, base_url, api_token):
    """TC-F-04: Archiwizacja zakładki i weryfikacja jej obecności w widoku archiwum."""
    created = _create_bookmark_via_api(
        base_url,
        api_token,
        url="https://example.org/tc-f-04",
        title="Archive Target TC-F-04",
    )
    bookmark_id = created["id"]
    driver = logged_in_driver

    try:
        driver.get(f"{base_url}/bookmarks?q=Archive+Target+TC-F-04")
        archive_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, f"button[name='archive'][value='{bookmark_id}']"))
        )
        archive_btn.click()

        WebDriverWait(driver, 10).until(
            lambda d: len(d.find_elements(By.CSS_SELECTOR, f"button[name='archive'][value='{bookmark_id}']")) == 0
        )

        driver.get(f"{base_url}/bookmarks/archived")
        assert "Archive Target TC-F-04" in driver.page_source
    finally:
        _delete_bookmark_by_id(base_url, api_token, bookmark_id)


def test_tc_f_05_unarchive_bookmark(logged_in_driver, base_url, api_token):
    """TC-F-05: Przywrócenie zakładki z archiwum na główną listę zakładek."""
    created = _create_bookmark_via_api(
        base_url,
        api_token,
        url="https://example.org/tc-f-05",
        title="Unarchive Target TC-F-05",
        is_archived=True,
    )
    bookmark_id = created["id"]
    driver = logged_in_driver

    try:
        driver.get(f"{base_url}/bookmarks/archived")
        assert "Unarchive Target TC-F-05" in driver.page_source

        unarchive_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, f"button[name='unarchive'][value='{bookmark_id}']"))
        )
        unarchive_btn.click()

        WebDriverWait(driver, 10).until(lambda d: "Unarchive Target TC-F-05" not in d.page_source)

        driver.get(f"{base_url}/bookmarks")
        assert "Unarchive Target TC-F-05" in driver.page_source
    finally:
        _delete_bookmark_by_id(base_url, api_token, bookmark_id)


def test_tc_f_06_delete_bookmark(logged_in_driver, base_url, api_token):
    """TC-F-06: Usunięcie zakładki z poziomu interfejsu użytkownika."""
    created = _create_bookmark_via_api(
        base_url,
        api_token,
        url="https://example.org/tc-f-06",
        title="Delete Target TC-F-06",
    )
    bookmark_id = created["id"]
    driver = logged_in_driver

    try:
        driver.get(f"{base_url}/bookmarks?q=Delete+Target+TC-F-06")
        delete_btn = WebDriverWait(driver, 10).until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, f"button[name='remove'][value='{bookmark_id}']"))
        )
        delete_btn.click()

        # Obsługa dwuetapowego potwierdzenia data-confirm w Linkding v1.47.0
        try:
            confirm_btn = WebDriverWait(driver, 3).until(
                EC.element_to_be_clickable(
                    (By.XPATH, "//button[normalize-space()='Confirm' or normalize-space()='Yes']")
                )
            )
            confirm_btn.click()
        except TimeoutException:
            pass

        WebDriverWait(driver, 10).until(
            lambda d: len(d.find_elements(By.CSS_SELECTOR, f"button[name='remove'][value='{bookmark_id}']")) == 0
        )

        driver.get(f"{base_url}/bookmarks")
        assert "Delete Target TC-F-06" not in driver.page_source
    finally:
        _delete_bookmark_by_id(base_url, api_token, bookmark_id)


def test_tc_f_09_login_and_api_token(driver, base_url):
    """TC-F-09: Logowanie do aplikacji i weryfikacja wygenerowania tokenu API w ustawieniach."""
    driver.get(f"{base_url}/login/")
    driver.find_element(By.ID, "id_username").send_keys("admin")
    driver.find_element(By.ID, "id_password").send_keys("TestPassword123!")
    driver.find_element(By.CSS_SELECTOR, "input[type='submit'], button[type='submit']").click()

    WebDriverWait(driver, 10).until(lambda d: d.current_url.rstrip("/").endswith("/bookmarks"))
    assert "/bookmarks" in driver.current_url

    token = get_api_token(driver, base_url)
    assert len(token) >= 20


def test_tc_f_10_unread_bookmark_and_filter(logged_in_driver, base_url, api_token):
    """TC-F-10: Dodanie zakładki jako nieprzeczytanej (Unread) i filtrowanie jej na liście."""
    target_url = "https://example.org/tc-f-10-unread"
    _delete_bookmark_by_url(base_url, api_token, target_url)
    driver = logged_in_driver

    try:
        driver.get(f"{base_url}/bookmarks/new")
        driver.find_element(By.ID, "id_url").send_keys(target_url)
        driver.find_element(By.ID, "id_title").send_keys("Unread Article TC-F-10")

        unread_checkbox = driver.find_element(By.ID, "id_unread")
        if not unread_checkbox.is_selected():
            unread_checkbox.click()
        assert unread_checkbox.is_selected()

        driver.find_element(By.CSS_SELECTOR, "input[type='submit'][value='Save']").click()
        WebDriverWait(driver, 15).until(lambda d: d.current_url.rstrip("/").endswith("/bookmarks"))

        search_input = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "input[name='q']"))
        )
        search_input.clear()
        search_input.send_keys("!unread")
        search_input.send_keys(Keys.RETURN)

        WebDriverWait(driver, 10).until(EC.url_contains("q="))
        assert "Unread Article TC-F-10" in driver.page_source
    finally:
        _delete_bookmark_by_url(base_url, api_token, target_url)


def test_tc_f_11_create_bundle(logged_in_driver, base_url):
    """TC-F-11: Utworzenie nowej paczki zakładek (Bundle) grupującej wpisy po tagu."""
    driver = logged_in_driver
    bundle_name = "Test Bundle TC-F-11"

    try:
        driver.get(f"{base_url}/bundles/new")
        name_input = WebDriverWait(driver, 10).until(EC.visibility_of_element_located((By.ID, "id_name")))
        name_input.send_keys(bundle_name)
        driver.find_element(By.ID, "id_any_tags").send_keys("python testing")
        driver.find_element(By.CSS_SELECTOR, "input[type='submit'][value='Save']").click()

        WebDriverWait(driver, 10).until(lambda d: "/bundles/new" not in d.current_url)
        assert bundle_name in driver.page_source
    finally:
        driver.get(f"{base_url}/bundles")
        remove_buttons = driver.find_elements(By.CSS_SELECTOR, "button[name='remove']")
        if remove_buttons:
            remove_buttons[0].click()
            try:
                confirm_btn = WebDriverWait(driver, 2).until(
                    EC.element_to_be_clickable(
                        (By.XPATH, "//button[normalize-space()='Confirm' or normalize-space()='Yes']")
                    )
                )
                confirm_btn.click()
            except TimeoutException:
                pass


def test_tc_f_12_add_bookmark_invalid_url_validation(logged_in_driver, base_url):
    """TC-F-12: Test negatywny UI — walidacja odrzucająca niepoprawny adres URL."""
    driver = logged_in_driver
    driver.get(f"{base_url}/bookmarks/new")

    driver.find_element(By.ID, "id_url").send_keys("niepoprawny-adres-url")
    driver.find_element(By.ID, "id_title").send_keys("Invalid URL Test")
    driver.find_element(By.CSS_SELECTOR, "input[type='submit'][value='Save']").click()

    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.ID, "id_url")))
    assert "/bookmarks/new" in driver.current_url
    page_lower = driver.page_source.lower()
    assert "valid url" in page_lower or "has-error" in page_lower or "form-input-hint" in page_lower