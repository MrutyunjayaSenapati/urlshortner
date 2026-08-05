"""Live smoke test: exercises every endpoint against a running server.

Usage:
    .venv\\Scripts\\python.exe -m uvicorn app.main:app --port 8000   # (other terminal)
    .venv\\Scripts\\python.exe scripts/smoke_test.py
"""

import sys
import time

import httpx

BASE_URL = "http://127.0.0.1:8000"

failures = []


def check(description, condition, extra=""):
    status = "PASS" if condition else "FAIL"
    print(f"[{status}] {description}{(' - ' + extra) if extra else ''}")
    if not condition:
        failures.append(description)


def main():
    c = httpx.Client(base_url=BASE_URL, timeout=10, follow_redirects=False)
    email = f"smoke{int(time.time())}@example.com"
    password = "smokePass123"

    r = c.get("/")
    check("health endpoint", r.status_code == 200 and r.json()["status"] == "ok")

    r = c.post(
        "/api/v1/users/register",
        json={"email": email, "password": password},
    )
    check("register", r.status_code == 201, f"status={r.status_code}")

    r = c.post(
        "/api/v1/users/register",
        json={"email": email, "password": password},
    )
    check("duplicate register -> 409", r.status_code == 409)

    r = c.post(
        "/api/v1/users/login",
        json={"email": email, "password": password},
    )
    check("login", r.status_code == 200)
    token = r.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    r = c.post(
        "/api/v1/users/login",
        json={"email": email, "password": "wrong-password"},
    )
    check("wrong password -> 401", r.status_code == 401)

    r = c.get("/api/v1/users/me", headers=headers)
    check("GET /me", r.status_code == 200 and r.json()["email"] == email)

    r = c.get("/api/v1/users/me")
    check("GET /me without token -> 401", r.status_code == 401)

    r = c.post(
        "/api/v1/urls",
        headers=headers,
        json={"original_url": "https://docs.python.org/3/"},
    )
    check("create short url", r.status_code == 201)
    short_url = r.json().get("short_code", "")

    r = c.get(f"/{short_url}")
    check("redirect -> 307", r.status_code == 307 and r.headers.get("location") == "https://docs.python.org/3/")

    r = c.get("/doesnotexist99")
    check("unknown code -> 404", r.status_code == 404)

    alias = f"smoke{int(time.time())}"

    r = c.post(
        "/api/v1/urls",
        headers=headers,
        json={"original_url": "https://gitlab.com", "custom_alias": alias},
    )
    check("custom alias", r.status_code == 201 and r.json()["short_code"] == alias)

    r = c.post(
        "/api/v1/urls",
        headers=headers,
        json={"original_url": "https://gitlab.com", "custom_alias": alias},
    )
    check("alias collision -> 409", r.status_code == 409)

    r = c.get("/api/v1/urls", headers=headers)
    check("list urls", r.status_code == 200 and len(r.json()) >= 2)

    c.get(f"/{alias}")
    c.get(f"/{alias}")
    r = c.get("/api/v1/urls", headers=headers)
    mine = [u for u in r.json() if u["short_code"] == alias]
    if mine:
        check("click counter increments", mine[0]["clicks"] == 2, f"clicks={mine[0]['clicks']}")
    else:
        check("click counter increments", False, "alias url missing")

    url_id = next(u for u in r.json() if u["short_code"] == short_url)["id"]
    r = c.delete(f"/api/v1/urls/{url_id}", headers=headers)
    check("delete url -> 204", r.status_code == 204)

    r = c.get(f"/{short_url}")
    check("deleted code -> 404", r.status_code == 404)

    print()
    if failures:
        print(f"SMOKE TEST FAILED: {len(failures)} check(s) failed:")
        for f in failures:
            print(f"  - {f}")
        sys.exit(1)
    print("SMOKE TEST PASSED - all endpoints working")


if __name__ == "__main__":
    main()
