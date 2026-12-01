"""Phase 4 authentication tests (HTTP-level).

Exercises registration, login, JWT handling and /api/auth/me against the running
server. Temporary users are removed again so the seed data stays intact.

Usage:
    cd backend
    venv\\Scripts\\python.exe tests\\auth_tests.py
"""

from __future__ import annotations

import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

BASE_URL = "http://127.0.0.1:8000"

results: list[tuple[str, bool]] = []


def record(name: str, passed: bool, detail: str = "") -> None:
    results.append((name, passed))
    suffix = f"  ({detail})" if detail else ""
    print(f"  [{'PASS' if passed else 'FAIL'}] {name}{suffix}")


def main() -> int:
    print("Phase 4 authentication tests")
    print("=" * 60)

    client = httpx.Client(base_url=BASE_URL, timeout=15.0)
    try:
        client.get("/")
    except httpx.HTTPError as exc:
        print(f"Cannot reach {BASE_URL}: {type(exc).__name__}: {exc}")
        print("Start the server first: uvicorn main:app --port 8000")
        return 2

    created_user_id: int | None = None
    stamp = int(time.time())
    email = f"phase4.auth.{stamp}@example.com"
    password = "Secret123"

    try:
        # --- Registration ---------------------------------------------------
        print("\n1. Registration")
        r = client.post(
            "/api/auth/register",
            json={"name": "Phase4 Auth", "email": email, "password": password},
        )
        body = r.json() if r.status_code == 201 else {}
        record("POST /api/auth/register -> 201", r.status_code == 201)
        record("register returns user_id", isinstance(body.get("user_id"), int))
        record("register never returns password_hash", "password_hash" not in body)
        record("register never returns password", "password" not in body)
        created_user_id = body.get("user_id")

        r = client.post(
            "/api/auth/register",
            json={"name": "Dup", "email": email, "password": password},
        )
        record("duplicate email -> 409", r.status_code == 409)

        r = client.post(
            "/api/auth/register",
            json={"name": "Short", "email": f"x{stamp}@example.com", "password": "123"},
        )
        record("short password -> 422", r.status_code == 422)

        r = client.post(
            "/api/auth/register",
            json={"name": "Bad", "email": "not-an-email", "password": password},
        )
        record("invalid email -> 422", r.status_code == 422)

        # --- Login ----------------------------------------------------------
        print("\n2. Login")
        r = client.post("/api/auth/login", json={"email": email, "password": password})
        login_body = r.json() if r.status_code == 200 else {}
        record("valid login -> 200", r.status_code == 200)
        record("login returns a token", bool(login_body.get("access_token")))
        record("login returns safe user", "password_hash" not in login_body.get("user", {}))
        token = login_body.get("access_token", "")

        r = client.post("/api/auth/login", json={"email": email, "password": "WrongPass"})
        record("wrong password -> 401", r.status_code == 401)

        r = client.post(
            "/api/auth/login",
            json={"email": f"nobody{stamp}@example.com", "password": password},
        )
        record("nonexistent user -> 401", r.status_code == 401)
        # Same error shape for wrong password and missing user (no enumeration).
        wrong = client.post(
            "/api/auth/login", json={"email": email, "password": "WrongPass"}
        ).json()
        missing = client.post(
            "/api/auth/login",
            json={"email": f"nobody{stamp}@example.com", "password": password},
        ).json()
        record("consistent auth error message", wrong.get("detail") == missing.get("detail"))

        # --- JWT / current user --------------------------------------------
        print("\n3. JWT and current user")
        r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        me = r.json() if r.status_code == 200 else {}
        record("GET /api/auth/me -> 200", r.status_code == 200)
        record("/me returns the right user", me.get("user_id") == created_user_id)
        record("/me never returns password_hash", "password_hash" not in me)

        r = client.get("/api/auth/me")
        record("/me without token -> 401", r.status_code == 401)

        r = client.get("/api/auth/me", headers={"Authorization": "Bearer not.a.real.token"})
        record("invalid JWT -> 401", r.status_code == 401)

        # Craft an expired token with the same secret/algorithm.
        from jose import jwt  # noqa: E402
        from config import settings  # noqa: E402

        expired = jwt.encode(
            {
                "sub": str(created_user_id),
                "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
            },
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM,
        )
        r = client.get("/api/auth/me", headers={"Authorization": f"Bearer {expired}"})
        record("expired JWT -> 401", r.status_code == 401)

    finally:
        client.close()
        if created_user_id is not None:
            from dao import UserDAO  # noqa: E402

            UserDAO().delete_user(created_user_id)
            print(f"      cleaned up temporary user {created_user_id}")

    passed = sum(1 for _, ok in results if ok)
    total = len(results)
    print("\n" + "=" * 60)
    print(f"Result: {passed}/{total} checks passed")
    if passed != total:
        print("\nFailed checks:")
        for name, ok in results:
            if not ok:
                print(f"  - {name}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
