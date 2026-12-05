import time
import requests


def _local_api_url(base_url: str) -> str:
    # Avoid WSL2 IPv6 fallback delay
    return base_url.replace("localhost", "127.0.0.1")


def test_tc_nf_02_api_response_time_and_pagination(base_url, api_token):
    """TC-NF-02: API list response time under 1000 ms and pagination."""
    api_base = _local_api_url(base_url)
    session = requests.Session()
    session.headers.update({"Authorization": f"Token {api_token}"})
    created_ids = []

    try:
        for i in range(5):
            r = session.post(
                f"{api_base}/api/bookmarks/",
                json={"url": f"https://example.org/perf-item-{i}", "title": f"Perf Bookmark {i}"},
                timeout=10,
            )
            assert r.status_code == 201
            created_ids.append(r.json()["id"])

        # Warm up HTTP connection pool
        warmup = session.get(f"{api_base}/api/bookmarks/", params={"limit": 1}, timeout=10)
        assert warmup.status_code == 200

        start = time.perf_counter()
        resp = session.get(
            f"{api_base}/api/bookmarks/",
            params={"limit": 50, "offset": 0},
            timeout=10,
        )
        elapsed_ms = (time.perf_counter() - start) * 1000

        assert resp.status_code == 200
        body = resp.json()
        assert "count" in body and "results" in body
        assert body["count"] >= 5
        assert elapsed_ms < 1000.0, f"Response time {elapsed_ms:.1f} ms exceeded 1000 ms SLA"
    finally:
        for bid in created_ids:
            session.delete(f"{api_base}/api/bookmarks/{bid}/", timeout=10)
        session.close()


def test_tc_nf_03_api_unauthorized_access(base_url):
    """TC-NF-03: Reject unauthorized API requests with HTTP 401."""
    api_base = _local_api_url(base_url)
    with requests.Session() as session:
        resp_no_token = session.get(f"{api_base}/api/bookmarks/", timeout=10)
        assert resp_no_token.status_code == 401

        resp_bad_token = session.get(
            f"{api_base}/api/bookmarks/",
            headers={"Authorization": "Token 0000000000000000000000000000000000000000"},
            timeout=10,
        )
        assert resp_bad_token.status_code == 401


def test_tc_nf_04_api_malformed_json_fault_tolerance(base_url, api_token):
    """TC-NF-04: Return HTTP 400 on malformed JSON payload."""
    api_base = _local_api_url(base_url)
    headers = {
        "Authorization": f"Token {api_token}",
        "Content-Type": "application/json",
    }
    resp = requests.post(
        f"{api_base}/api/bookmarks/",
        data='{"url": "https://example.org", "broken_json": ',
        headers=headers,
        timeout=10,
    )
    assert resp.status_code == 400