import sqlalchemy as sa

from app.db.session import SessionLocal

URLS = "/api/v1/urls"


def test_create_short_url(client, auth_headers):
    r = client.post(
        URLS, headers=auth_headers, json={"original_url": "https://example.com"}
    )
    assert r.status_code == 201
    body = r.json()
    assert body["original_url"] == "https://example.com/"
    assert len(body["short_code"]) == 8
    assert body["clicks"] == 0
    assert body["short_url"].endswith(body["short_code"])


def test_create_requires_auth(client):
    r = client.post(URLS, json={"original_url": "https://example.com"})
    assert r.status_code == 401


def test_create_custom_alias(client, auth_headers):
    r = client.post(
        URLS,
        headers=auth_headers,
        json={"original_url": "https://example.com", "custom_alias": "myalias"},
    )
    assert r.status_code == 201
    assert r.json()["short_code"] == "myalias"


def test_create_alias_collision(client, auth_headers):
    payload = {
        "original_url": "https://example.com",
        "custom_alias": "taken",
    }
    assert client.post(URLS, headers=auth_headers, json=payload).status_code == 201
    assert client.post(URLS, headers=auth_headers, json=payload).status_code == 409


def test_create_invalid_alias(client, auth_headers):
    r = client.post(
        URLS,
        headers=auth_headers,
        json={"original_url": "https://example.com", "custom_alias": "bad alias"},
    )
    assert r.status_code == 422


def test_create_invalid_url_scheme(client, auth_headers):
    r = client.post(
        URLS,
        headers=auth_headers,
        json={"original_url": "javascript:alert(1)"},
    )
    assert r.status_code == 422


def test_redirect(client, auth_headers):
    created = client.post(
        URLS, headers=auth_headers, json={"original_url": "https://example.com"}
    ).json()
    r = client.get(f"/{created['short_code']}", follow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"] == "https://example.com/"


def test_redirect_unknown_404(client):
    assert client.get("/NOPE123", follow_redirects=False).status_code == 404


def test_redirect_expired_410(client, auth_headers):
    created = client.post(
        URLS,
        headers=auth_headers,
        json={
            "original_url": "https://example.com",
            "expires_at": "2030-01-01T00:00:00Z",
        },
    ).json()
    db = SessionLocal()
    db.execute(
        sa.text("UPDATE urls SET expires_at = '2020-01-01' WHERE short_code = :c"),
        {"c": created["short_code"]},
    )
    db.commit()
    db.close()
    r = client.get(f"/{created['short_code']}", follow_redirects=False)
    assert r.status_code == 410


def test_click_counter_increments(client, auth_headers):
    created = client.post(
        URLS, headers=auth_headers, json={"original_url": "https://example.com"}
    ).json()
    code = created["short_code"]
    client.get(f"/{code}", follow_redirects=False)
    client.get(f"/{code}", follow_redirects=False)
    urls = client.get(URLS, headers=auth_headers).json()
    mine = [u for u in urls if u["short_code"] == code][0]
    assert mine["clicks"] == 2


def test_list_urls_scoped_to_user(client, make_user_headers):
    a = make_user_headers("a@b.co")
    b = make_user_headers("b@b.co")
    client.post(URLS, headers=a, json={"original_url": "https://a.com"})
    client.post(URLS, headers=b, json={"original_url": "https://b.com"})
    a_urls = client.get(URLS, headers=a).json()
    assert [u["original_url"] for u in a_urls] == ["https://a.com/"]


def test_delete_own_url(client, auth_headers):
    created = client.post(
        URLS, headers=auth_headers, json={"original_url": "https://example.com"}
    ).json()
    r = client.delete(f"{URLS}/{created['id']}", headers=auth_headers)
    assert r.status_code == 204
    assert client.get(f"/{created['short_code']}", follow_redirects=False).status_code == 404


def test_delete_other_users_url_404(client, make_user_headers):
    a = make_user_headers("a@b.co")
    b = make_user_headers("b@b.co")
    created = client.post(
        URLS, headers=a, json={"original_url": "https://example.com"}
    ).json()
    assert client.delete(f"{URLS}/{created['id']}", headers=b).status_code == 404
