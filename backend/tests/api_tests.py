"""Phase 3 API verification script.

Hits the running FastAPI server (default http://127.0.0.1:8000) and checks the
new DAO-backed routes plus the preserved health endpoint. Temporary rows it
creates are removed again.

Usage:
    cd backend
    venv\\Scripts\\python.exe tests\\api_tests.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import httpx

BASE_URL = "http://127.0.0.1:8000"

results: list[tuple[str, bool]] = []


def record(name: str, passed: bool, detail: str = "") -> None:
    results.append((name, passed))
    suffix = f"  ({detail})" if detail else ""
    print(f"  [{'PASS' if passed else 'FAIL'}] {name}{suffix}")


def main() -> int:
    print("Phase 3 API verification")
    print("=" * 60)

    client = httpx.Client(base_url=BASE_URL, timeout=15.0)

    # Wait for the server to be reachable.
    try:
        client.get("/")
    except httpx.HTTPError as exc:
        print(f"Cannot reach {BASE_URL}: {type(exc).__name__}: {exc}")
        print("Start the server first: uvicorn main:app --port 8000")
        return 2

    # --- 1. Health + docs ---------------------------------------------------
    print("\n1. Health and documentation")
    r = client.get("/")
    record("GET / -> 200", r.status_code == 200)
    r = client.get("/api/health")
    record("GET /api/health -> 200", r.status_code == 200)
    record('health database=connected',
           r.status_code == 200 and r.json().get("database") == "connected")
    r = client.get("/docs")
    record("GET /docs -> 200 (Swagger UI)", r.status_code == 200)

    spec = client.get("/openapi.json").json()
    paths = spec.get("paths", {})
    for path in [
        "/api/users/{user_id}",
        "/api/players",
        "/api/players/{player_id}",
        "/api/matches",
        "/api/matches/{match_id}",
        "/api/teams",
        "/api/teams/{team_id}",
        "/api/teams/{team_id}/validate",
        "/api/teams/{team_id}/players",
        "/api/teams/{team_id}/players/{player_id}",
        "/api/teams/{team_id}/captain",
        "/api/teams/{team_id}/vice-captain",
        "/api/auth/register",
        "/api/auth/login",
        "/api/auth/me",
    ]:
        record(f"OpenAPI registers {path}", path in paths)

    # --- 2. Players ---------------------------------------------------------
    print("\n2. Player endpoints")
    r = client.get("/api/players")
    players = r.json() if r.status_code == 200 else []
    record("GET /api/players -> list", r.status_code == 200 and len(players) >= 30,
           f"count={len(players)}")

    if players:
        pid = players[0]["player_id"]
        r = client.get(f"/api/players/{pid}")
        record("GET /api/players/{id} -> record",
               r.status_code == 200 and r.json()["player_id"] == pid)

    r = client.get("/api/players", params={"role": "Batsman"})
    batsmen = r.json() if r.status_code == 200 else []
    record("GET /api/players?role=Batsman",
           r.status_code == 200 and len(batsmen) > 0
           and all(p["role"] == "Batsman" for p in batsmen), f"count={len(batsmen)}")

    r = client.get("/api/players", params={"search": "Dev"})
    record("GET /api/players?search=Dev", r.status_code == 200)

    r = client.get("/api/players/99999999")
    record("GET invalid player id -> 404", r.status_code == 404)

    # --- 3. Matches ---------------------------------------------------------
    print("\n3. Match endpoints")
    r = client.get("/api/matches")
    matches = r.json() if r.status_code == 200 else []
    record("GET /api/matches -> list", r.status_code == 200 and len(matches) >= 5,
           f"count={len(matches)}")

    if matches:
        mid = matches[0]["match_id"]
        r = client.get(f"/api/matches/{mid}")
        record("GET /api/matches/{id} -> record",
               r.status_code == 200 and r.json()["match_id"] == mid)

    r = client.get("/api/matches", params={"status": "UPCOMING"})
    record("GET /api/matches?status=UPCOMING",
           r.status_code == 200 and all(m["status"] == "UPCOMING" for m in r.json()))

    record("GET invalid match id -> 404", client.get("/api/matches/99999999").status_code == 404)

    # --- 4. Users -----------------------------------------------------------
    print("\n4. User endpoints")
    r = client.get("/api/users")
    record("GET /api/users -> list", r.status_code == 200 and len(r.json()) >= 2)
    r = client.get("/api/users/1")
    body = r.json() if r.status_code == 200 else {}
    record("GET /api/users/{id} -> record", r.status_code == 200 and body.get("user_id") == 1)
    record("user response hides password_hash", "password_hash" not in body)
    record("GET invalid user id -> 404", client.get("/api/users/99999999").status_code == 404)

    # --- 5. Teams -----------------------------------------------------------
    print("\n5. Team endpoints")
    # Phase 4: team endpoints require authentication, so an unauthenticated
    # request is rejected before the team id is looked up.
    record("GET team without auth -> 401",
           client.get("/api/teams/99999999").status_code == 401)

    # --- 6. Write path + error mapping --------------------------------------
    print("\n6. Write path and error mapping")
    created_player_id = None
    try:
        r = client.post("/api/players", json={
            "name": "Phase3 API Temp", "role": "Bowler", "price": 8.0, "country": "India",
        })
        record("POST /api/players -> 201", r.status_code == 201)
        if r.status_code == 201:
            created_player_id = r.json()["player_id"]

        r = client.post("/api/players", json={
            "name": "Bad", "role": "Coach", "price": 8.0, "country": "India",
        })
        record("POST /api/players invalid role -> 422", r.status_code == 422)

        # Phase 4: creating a team now requires authentication and takes the
        # owner from the JWT, so an unauthenticated request is rejected (401).
        r = client.post("/api/teams", json={
            "match_id": 1, "team_name": "Unauthenticated",
        })
        record("POST /api/teams without auth -> 401", r.status_code == 401)
    finally:
        if created_player_id is not None:
            # Clean up via the data layer so the seed data stays intact.
            sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
            from dao import PlayerDAO  # noqa: E402

            PlayerDAO().delete_player(created_player_id)
            print(f"      cleaned up temporary player {created_player_id}")

    client.close()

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
