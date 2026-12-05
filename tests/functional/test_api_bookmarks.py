import requests


def test_tc_f_07_api_bookmark_crud_lifecycle(base_url, api_token):
    """TC-F-07: Pełny cykl życia zakładki przez REST API (POST -> GET -> PATCH -> DELETE)."""
    headers = {"Authorization": f"Token {api_token}"}
    payload = {
        "url": "https://docs.python.org/3/",
        "title": "Python 3 Documentation",
        "description": "Oficjalna dokumentacja języka Python 3",
        "tag_names": ["python", "docs-api"],
    }

    # 1. CREATE
    create_resp = requests.post(f"{base_url}/api/bookmarks/", json=payload, headers=headers, timeout=10)
    assert create_resp.status_code == 201
    created = create_resp.json()
    bookmark_id = created["id"]
    assert created["title"] == "Python 3 Documentation"
    assert set(created["tag_names"]) == {"python", "docs-api"}

    try:
        # 2. READ
        get_resp = requests.get(f"{base_url}/api/bookmarks/{bookmark_id}/", headers=headers, timeout=10)
        assert get_resp.status_code == 200
        assert get_resp.json()["url"] == "https://docs.python.org/3/"

        # 3. UPDATE
        patch_resp = requests.patch(
            f"{base_url}/api/bookmarks/{bookmark_id}/",
            json={"title": "Python 3 Docs - Updated", "is_archived": True},
            headers=headers,
            timeout=10,
        )
        assert patch_resp.status_code == 200
        updated = patch_resp.json()
        assert updated["title"] == "Python 3 Docs - Updated"
        assert updated["is_archived"] is True
    finally:
        # 4. DELETE
        del_resp = requests.delete(f"{base_url}/api/bookmarks/{bookmark_id}/", headers=headers, timeout=10)
        assert del_resp.status_code == 204

    check_deleted = requests.get(f"{base_url}/api/bookmarks/{bookmark_id}/", headers=headers, timeout=10)
    assert check_deleted.status_code == 404


def test_tc_f_08_api_search_and_tag_filtering(base_url, api_token):
    """TC-F-08: Filtrowanie zakładek po tagach przez endpoint /api/bookmarks/."""
    headers = {"Authorization": f"Token {api_token}"}
    payload = {
        "url": "https://pytest.org",
        "title": "Pytest Framework",
        "tag_names": ["testing-suite"],
    }

    create_resp = requests.post(f"{base_url}/api/bookmarks/", json=payload, headers=headers, timeout=10)
    assert create_resp.status_code == 201
    bookmark_id = create_resp.json()["id"]

    try:
        search_resp = requests.get(
            f"{base_url}/api/bookmarks/",
            params={"q": "#testing-suite"},
            headers=headers,
            timeout=10,
        )
        assert search_resp.status_code == 200
        results = search_resp.json().get("results", [])
        assert any(item["id"] == bookmark_id for item in results)
    finally:
        requests.delete(f"{base_url}/api/bookmarks/{bookmark_id}/", headers=headers, timeout=10)


def test_tc_f_13_api_check_duplicate_url(base_url, api_token):
    """TC-F-13: Weryfikacja wykrywania duplikatów URL przez endpoint /api/bookmarks/check/."""
    headers = {"Authorization": f"Token {api_token}"}
    target_url = "https://example.org/tc-f-13-duplicate-check"

    # Przed dodaniem endpoint /check/ powinien zwrócić bookmark: null
    before_resp = requests.get(
        f"{base_url}/api/bookmarks/check/",
        params={"url": target_url},
        headers=headers,
        timeout=10,
    )
    assert before_resp.status_code == 200
    assert before_resp.json()["bookmark"] is None

    create_resp = requests.post(
        f"{base_url}/api/bookmarks/",
        json={"url": target_url, "title": "Duplicate Check Target"},
        headers=headers,
        timeout=10,
    )
    assert create_resp.status_code == 201
    bookmark_id = create_resp.json()["id"]

    try:
        after_resp = requests.get(
            f"{base_url}/api/bookmarks/check/",
            params={"url": target_url},
            headers=headers,
            timeout=10,
        )
        assert after_resp.status_code == 200
        existing = after_resp.json()["bookmark"]
        assert existing is not None
        assert existing["id"] == bookmark_id
    finally:
        requests.delete(f"{base_url}/api/bookmarks/{bookmark_id}/", headers=headers, timeout=10)


def test_tc_f_14_api_create_and_list_tags(base_url, api_token):
    """TC-F-14: Tworzenie i pobieranie listy tagów przez endpoint /api/tags/."""
    headers = {"Authorization": f"Token {api_token}"}
    tag_name = "iso25010-qa-tag"

    create_resp = requests.post(
        f"{base_url}/api/tags/",
        json={"name": tag_name},
        headers=headers,
        timeout=10,
    )
    assert create_resp.status_code in (200, 201)

    list_resp = requests.get(f"{base_url}/api/tags/", headers=headers, timeout=10)
    assert list_resp.status_code == 200
    tags = list_resp.json().get("results", [])
    assert any(t["name"] == tag_name for t in tags)


def test_tc_f_15_api_invalid_url_rejected(base_url, api_token):
    """TC-F-15: Test negatywny API — odrzucenie niepoprawnego URL kodem 400 Bad Request."""
    headers = {"Authorization": f"Token {api_token}"}
    resp = requests.post(
        f"{base_url}/api/bookmarks/",
        json={"url": "niepoprawny-format-url", "title": "Invalid API Bookmark"},
        headers=headers,
        timeout=10,
    )
    assert resp.status_code == 400
    assert "url" in resp.json()