import json
import os
import re
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait


BASE_URL = os.getenv("LINKDING_BASE_URL", "http://127.0.0.1:9090").rstrip("/")
USERNAME = os.getenv("LINKDING_USERNAME", "admin")
PASSWORD = os.getenv("LINKDING_PASSWORD", "TestPassword123!")
ARTIFACTS_DIR = Path("reports/llm_artifacts")


VIEWS = [
    {
        "id": "01_login",
        "name": "Login Screen",
        "route": "/login/",
        "auth_required": False,
        "context": "Unauthenticated user signing into Linkding.",
    },
    {
        "id": "02_bookmarks_list",
        "name": "Bookmarks Dashboard",
        "route": "/bookmarks",
        "auth_required": True,
        "context": "Authenticated user browsing, searching, and managing saved bookmarks.",
    },
    {
        "id": "03_add_bookmark",
        "name": "Add Bookmark Form",
        "route": "/bookmarks/new",
        "auth_required": True,
        "context": "Authenticated user adding a new URL with title, description, tags, and flags.",
    },
    {
        "id": "04_settings_integrations",
        "name": "Integrations & API Settings",
        "route": "/settings/integrations",
        "auth_required": True,
        "context": "Authenticated user configuring REST API tokens, bookmarklets, and browser extensions.",
    },
]


def _clean_html(raw_html: str, max_chars: int = 12000) -> str:
    """Strip scripts/styles/svg and collapse whitespace to keep DOM compact for LLM context."""
    cleaned = re.sub(r"<(script|style|svg)\b[^>]*>.*?</\1>", "", raw_html, flags=re.DOTALL | re.IGNORECASE)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned[:max_chars]


def _build_driver() -> webdriver.Chrome:
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--window-size=1440,900")
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    return webdriver.Chrome(options=options)


def collect_views() -> Path:
    """Capture PNG screenshots and cleaned HTML snapshots for all target views."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    driver = _build_driver()
    manifest = []
    logged_in = False

    try:
        for view in VIEWS:
            if view["auth_required"] and not logged_in:
                driver.get(f"{BASE_URL}/login/")
                driver.find_element(By.ID, "id_username").send_keys(USERNAME)
                driver.find_element(By.ID, "id_password").send_keys(PASSWORD)
                driver.find_element(By.CSS_SELECTOR, "input[type='submit'], button[type='submit']").click()
                WebDriverWait(driver, 10).until(lambda d: d.current_url.rstrip("/").endswith("/bookmarks"))
                logged_in = True

            target_url = f"{BASE_URL}{view['route']}"
            driver.get(target_url)
            WebDriverWait(driver, 10).until(lambda d: d.execute_script("return document.readyState") == "complete")

            png_path = ARTIFACTS_DIR / f"{view['id']}.png"
            html_path = ARTIFACTS_DIR / f"{view['id']}.html"

            driver.save_screenshot(str(png_path))
            html_path.write_text(_clean_html(driver.page_source), encoding="utf-8")

            manifest.append(
                {
                    **view,
                    "url": target_url,
                    "screenshot_path": str(png_path.as_posix()),
                    "html_path": str(html_path.as_posix()),
                }
            )
            print(f"[OK] Captured {view['id']} -> {png_path}")
    finally:
        driver.quit()

    manifest_path = ARTIFACTS_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\nSaved manifest: {manifest_path}")
    return manifest_path


if __name__ == "__main__":
    collect_views()