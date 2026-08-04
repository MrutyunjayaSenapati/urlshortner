REGISTER = "/api/v1/users/register"
LOGIN = "/api/v1/users/login"
ME = "/api/v1/users/me"


def test_register_creates_user(client):
    r = client.post(
        REGISTER, json={"email": "a@b.co", "password": "password123"}
    )
    assert r.status_code == 201
    body = r.json()
    assert body["email"] == "a@b.co"
    assert "id" in body
    assert "hashed_password" not in body


def test_register_duplicate_email_conflict(client):
    payload = {"email": "dup@b.co", "password": "password123"}
    assert client.post(REGISTER, json=payload).status_code == 201
    assert client.post(REGISTER, json=payload).status_code == 409


def test_register_invalid_email(client):
    r = client.post(
        REGISTER, json={"email": "not-an-email", "password": "password123"}
    )
    assert r.status_code == 422


def test_register_short_password(client):
    r = client.post(REGISTER, json={"email": "a@b.co", "password": "short"})
    assert r.status_code == 422


def test_register_overlong_password(client):
    r = client.post(
        REGISTER, json={"email": "a@b.co", "password": "x" * 100}
    )
    assert r.status_code == 422


def test_login_success(client):
    payload = {"email": "l@b.co", "password": "password123"}
    client.post(REGISTER, json=payload)
    r = client.post(LOGIN, json=payload)
    assert r.status_code == 200
    assert r.json()["token_type"] == "bearer"
    assert r.json()["access_token"]


def test_login_wrong_password(client):
    client.post(
        REGISTER, json={"email": "w@b.co", "password": "password123"}
    )
    r = client.post(LOGIN, json={"email": "w@b.co", "password": "wrongpass"})
    assert r.status_code == 401


def test_login_unknown_email_same_401(client):
    r = client.post(
        LOGIN, json={"email": "ghost@b.co", "password": "password123"}
    )
    assert r.status_code == 401


def test_me_requires_token(client):
    assert client.get(ME).status_code == 401


def test_me_rejects_garbage_token(client):
    r = client.get(ME, headers={"Authorization": "Bearer garbage"})
    assert r.status_code == 401


def test_me_returns_current_user(client, auth_headers):
    r = client.get(ME, headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["email"] == "tester@example.com"
