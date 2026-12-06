import os
import random
from locust import HttpUser, between, events, task


SEARCH_QUERIES = ["python", "docs", "testing", "#python", "example"]
CHECK_URLS = [
    "https://example.com",
    "https://docs.python.org/3/",
    "https://pytest.org",
]


@events.test_start.add_listener
def validate_token_on_start(environment, **kwargs):
    """Stop the test early if LINKDING_API_TOKEN is missing."""
    if not os.getenv("LINKDING_API_TOKEN"):
        raise RuntimeError(
            "Missing LINKDING_API_TOKEN environment variable. "
            'Set it before running Locust, e.g.: $env:LINKDING_API_TOKEN="your_token"'
        )


class LinkdingUser(HttpUser):
    """TC-NF-01: Simulates concurrent users browsing and searching Linkding REST API."""

    wait_time = between(0.5, 1.5)

    def on_start(self):
        """Runs once per virtual user upon spawning."""
        token = os.getenv("LINKDING_API_TOKEN", "")
        self.headers = {"Authorization": f"Token {token}"}

    @task(5)
    def list_bookmarks(self):
        """Most common action: fetch paginated list of bookmarks."""
        self.client.get(
            "/api/bookmarks/",
            params={"limit": 20, "offset": 0},
            headers=self.headers,
            name="GET /api/bookmarks/ (list)",
        )

    @task(3)
    def search_bookmarks(self):
        """Search bookmarks using varying keywords and tags."""
        query = random.choice(SEARCH_QUERIES)
        self.client.get(
            "/api/bookmarks/",
            params={"q": query},
            headers=self.headers,
            name="GET /api/bookmarks/?q=...",
        )

    @task(2)
    def list_tags(self):
        """Fetch available tags."""
        self.client.get(
            "/api/tags/",
            headers=self.headers,
            name="GET /api/tags/",
        )

    @task(1)
    def check_duplicate_url(self):
        """Check whether a URL is already saved (browser extension flow)."""
        url = random.choice(CHECK_URLS)
        self.client.get(
            "/api/bookmarks/check/",
            params={"url": url},
            headers=self.headers,
            name="GET /api/bookmarks/check/",
        )