"""Phase 4 fantasy-team tests.

Part 1 exercises the team endpoints over HTTP (auth, ownership, add/remove,
captain/vice-captain, validation). Part 2 calls ``TeamService`` directly with
temporary records to prove the composition rules deterministically (11 players,
duplicate, role limits, budget, captain rules, ownership).

All temporary rows are removed again.

Usage:
    cd backend
    venv\\Scripts\\python.exe tests\\team_tests.py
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


def expect_raises(name: str, exc_type, fn) -> None:
    """Record PASS if ``fn`` raises ``exc_type`` (and nothing else)."""
    try:
        fn()
    except exc_type as exc:  # expected
        record(f"{name} (rejected: {type(exc).__name__})", True)
        return
    except Exception as exc:  # noqa: BLE001 - unexpected error type
        record(f"{name} (WRONG error {type(exc).__name__}: {exc})", False)
        return
    record(f"{name} (NOT rejected)", False)


def register(client: httpx.Client, name: str, email: str, password: str) -> tuple[int, str]:
    """Register a user and return ``(user_id, token)``."""
    r = client.post(
        "/api/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    user_id = r.json()["user_id"]
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    return user_id, r.json()["access_token"]


def select_seed_eleven(players: list[dict]) -> list[dict]:
    """Pick a valid 11-player team from the seed players (cheapest valid mix)."""
    minimums = {"Wicket-Keeper": 1, "Batsman": 3, "All-Rounder": 1, "Bowler": 3}
    maximums = {"Wicket-Keeper": 4, "Batsman": 5, "All-Rounder": 4, "Bowler": 5}
    by_role: dict[str, list[dict]] = {}
    for p in players:
        by_role.setdefault(p["role"], []).append(p)
    for role in by_role:
        by_role[role].sort(key=lambda p: p["price"])

    chosen: list[dict] = []
    counts: dict[str, int] = {}
    for role, minimum in minimums.items():
        for p in by_role.get(role, [])[:minimum]:
            chosen.append(p)
            counts[role] = counts.get(role, 0) + 1

    chosen_ids = {p["player_id"] for p in chosen}
    rest = sorted(
        (p for p in players if p["player_id"] not in chosen_ids),
        key=lambda p: p["price"],
    )
    for p in rest:
        if len(chosen) >= 11:
            break
        if counts.get(p["role"], 0) >= maximums[p["role"]]:
            continue
        chosen.append(p)
        counts[p["role"]] = counts.get(p["role"], 0) + 1
    return chosen


def api_part() -> None:
    print("\n1. Team endpoints (HTTP)")
    from dao import TeamDAO, UserDAO  # noqa: E402

    client = httpx.Client(base_url=BASE_URL, timeout=15.0)
    stamp = int(time.time())
    user_a = user_b = None
    team_ids: list[int] = []
    try:
        user_a, token_a = register(client, "Team A", f"phase4.ta.{stamp}@example.com", "Secret123")
        user_b, token_b = register(client, "Team B", f"phase4.tb.{stamp}@example.com", "Secret123")
        ha = {"Authorization": f"Bearer {token_a}"}
        hb = {"Authorization": f"Bearer {token_b}"}

        # create team (match 6 is UPCOMING)
        r = client.post("/api/teams", json={"team_name": "API XI", "match_id": 6}, headers=ha)
        record("POST /api/teams -> 201", r.status_code == 201)
        team = r.json() if r.status_code == 201 else {}
        team_id = team.get("team_id")
        if team_id:
            team_ids.append(team_id)
        record("created team belongs to caller", team.get("user_id") == user_a)

        r = client.post("/api/teams", json={"team_name": "No Auth", "match_id": 6})
        record("POST /api/teams without auth -> 401", r.status_code == 401)

        r = client.get("/api/teams", headers=ha)
        record("GET /api/teams lists my team", r.status_code == 200
               and any(t["team_id"] == team_id for t in r.json()))

        r = client.get(f"/api/teams/{team_id}", headers=hb)
        record("other user's team -> 403", r.status_code == 403)
        record("other user's team list is empty", client.get("/api/teams", headers=hb).json() == [])

        r = client.get("/api/teams/99999999", headers=ha)
        record("nonexistent team -> 404", r.status_code == 404)

        r = client.get(f"/api/teams/{team_id}", headers=ha)
        detail = r.json() if r.status_code == 200 else {}
        record("GET /api/teams/{id} -> 200", r.status_code == 200)
        record("empty team is invalid", detail.get("validation", {}).get("valid") is False)

        # add a valid 11-player team
        players = client.get("/api/players").json()
        eleven = select_seed_eleven(players)
        added = 0
        for p in eleven:
            rr = client.post(
                f"/api/teams/{team_id}/players",
                json={"player_id": p["player_id"]},
                headers=ha,
            )
            if rr.status_code == 201:
                added += 1
        record("add 11 players -> 201 each", added == 11, f"added={added}")

        # duplicate
        r = client.post(
            f"/api/teams/{team_id}/players",
            json={"player_id": eleven[0]["player_id"]},
            headers=ha,
        )
        record("duplicate player -> 409", r.status_code == 409)

        # 12th player (team already full)
        outside = next(
            p for p in players if p["player_id"] not in {x["player_id"] for x in eleven}
        )
        r = client.post(
            f"/api/teams/{team_id}/players",
            json={"player_id": outside["player_id"]},
            headers=ha,
        )
        record("12th player -> 400", r.status_code == 400)

        # nonexistent player
        r = client.post(
            f"/api/teams/{team_id}/players",
            json={"player_id": 99999999},
            headers=ha,
        )
        record("nonexistent player -> 404", r.status_code == 404)

        # captain / vice-captain
        r = client.put(
            f"/api/teams/{team_id}/captain",
            json={"player_id": eleven[0]["player_id"]},
            headers=ha,
        )
        record("set captain -> 200", r.status_code == 200)
        r = client.put(
            f"/api/teams/{team_id}/vice-captain",
            json={"player_id": eleven[1]["player_id"]},
            headers=ha,
        )
        record("set vice-captain -> 200", r.status_code == 200)

        r = client.put(
            f"/api/teams/{team_id}/vice-captain",
            json={"player_id": eleven[0]["player_id"]},
            headers=ha,
        )
        record("captain == vice-captain -> 400", r.status_code == 400)

        r = client.put(
            f"/api/teams/{team_id}/captain",
            json={"player_id": outside["player_id"]},
            headers=ha,
        )
        record("captain outside team -> 400", r.status_code == 400)

        # validation now valid
        r = client.get(f"/api/teams/{team_id}/validate", headers=ha)
        v = r.json() if r.status_code == 200 else {}
        record("valid team -> valid=true, 11 players",
               v.get("valid") is True and v.get("player_count") == 11, str(v.get("errors")))
        record("validation reports captain & vice-captain",
               bool(v.get("captain")) and bool(v.get("vice_captain")))
        record("budget_used within budget",
               0 < v.get("budget_used", 999) <= 100)

        # remove player
        r = client.delete(
            f"/api/teams/{team_id}/players/{eleven[0]['player_id']}", headers=ha
        )
        record("remove player -> 200", r.status_code == 200)
        r = client.delete(
            f"/api/teams/{team_id}/players/{eleven[0]['player_id']}", headers=ha
        )
        record("remove missing player -> 404", r.status_code == 404)
        v = client.get(f"/api/teams/{team_id}/validate", headers=ha).json()
        record("after removal team is invalid (10 players)",
               v.get("valid") is False and v.get("player_count") == 10)
    finally:
        for tid in team_ids:
            TeamDAO().delete_team(tid)
        if user_a is not None:
            UserDAO().delete_user(user_a)
        if user_b is not None:
            UserDAO().delete_user(user_b)
        print(f"      cleaned up API teams/users (teams={team_ids})")
        client.close()


def service_part() -> None:
    print("\n2. Team composition rules (TeamService, deterministic)")
    from dao import MatchDAO, PlayerDAO, TeamDAO  # noqa: E402
    from exceptions import (  # noqa: E402
        BudgetExceededError,
        CaptainNotInTeamError,
        CaptainViceCaptainConflictError,
        DuplicatePlayerError,
        InvalidRoleCompositionError,
        MaximumPlayersError,
        UnauthorizedTeamAccessError,
    )
    from services import TeamService

    player_dao = PlayerDAO()
    match_dao = MatchDAO()
    team_dao = TeamDAO()
    service = TeamService(team_dao=team_dao, player_dao=player_dao)

    match_id = None
    player_ids: list[int] = []
    try:
        match = match_dao.create_match(
            "Phase4 Svc A",
            "Phase4 Svc B",
            (datetime.now(timezone.utc) + timedelta(days=3)).isoformat(),
            "UPCOMING",
        )
        match_id = match["match_id"]

        def make_player(role: str, price: float) -> int:
            row = player_dao.create_player(f"P4 {role} {price}", role, price, "India")
            player_ids.append(row["player_id"])
            return row["player_id"]

        wks = [make_player("Wicket-Keeper", 6.0) for _ in range(2)]
        bats = [make_player("Batsman", 6.0) for _ in range(6)]
        ars = [make_player("All-Rounder", 6.0) for _ in range(3)]
        bowls = [make_player("Bowler", 6.0) for _ in range(4)]
        expensive = make_player("Batsman", 95.0)

        # --- full valid team ---
        team = service.create_team(user_id=1, team_name="Svc XI", match_id=match_id)
        team_id = team["team_id"]
        valid_eleven = [wks[0], bats[0], bats[1], bats[2], ars[0], ars[1], ars[2],
                        bowls[0], bowls[1], bowls[2], bowls[3]]
        for pid in valid_eleven:
            service.add_player(team_id, pid, 1)
        record("add 11 players within budget", len(valid_eleven) == 11)

        v = service.validate_team(team_id, 1)
        record("incomplete captain -> not valid yet", v["valid"] is False)
        expect_raises("12th player", MaximumPlayersError,
                      lambda: service.add_player(team_id, expensive, 1))
        expect_raises("duplicate player", DuplicatePlayerError,
                      lambda: service.add_player(team_id, valid_eleven[0], 1))

        service.set_captain(team_id, valid_eleven[0], 1)
        service.set_vice_captain(team_id, valid_eleven[1], 1)
        v = service.validate_team(team_id, 1)
        record("valid team passes validation", v["valid"] is True, str(v["errors"]))
        record("budget_used == 66.0", v["budget_used"] == 66.0, str(v["budget_used"]))
        record("role_summary correct",
               v["role_summary"] == {"Wicket-Keeper": 1, "Batsman": 3,
                                     "All-Rounder": 3, "Bowler": 4},
               str(v["role_summary"]))

        # --- role maximum ---
        role_team = service.create_team(user_id=1, team_name="Role XI", match_id=match_id)
        role_team_id = role_team["team_id"]
        for pid in bats[:5]:
            service.add_player(role_team_id, pid, 1)
        expect_raises("6th batsman (role max 5)", InvalidRoleCompositionError,
                      lambda: service.add_player(role_team_id, bats[5], 1))

        # --- budget ---
        budget_team = service.create_team(user_id=1, team_name="Budget XI", match_id=match_id)
        budget_team_id = budget_team["team_id"]
        service.add_player(budget_team_id, expensive, 1)  # 95.0 <= 100
        expect_raises("player exceeding budget", BudgetExceededError,
                      lambda: service.add_player(budget_team_id, wks[0], 1))  # 95 + 6 > 100

        # --- captain rules ---
        cap_team = service.create_team(user_id=1, team_name="Cap XI", match_id=match_id)
        cap_team_id = cap_team["team_id"]
        service.add_player(cap_team_id, wks[0], 1)
        expect_raises("captain outside team", CaptainNotInTeamError,
                      lambda: service.set_captain(cap_team_id, wks[1], 1))
        service.set_captain(cap_team_id, wks[0], 1)
        expect_raises("vice-captain cannot equal captain", CaptainViceCaptainConflictError,
                      lambda: service.set_vice_captain(cap_team_id, wks[0], 1))

        # --- ownership ---
        expect_raises("accessing another user's team", UnauthorizedTeamAccessError,
                      lambda: service.get_team_detail(team_id, 2))
        expect_raises("modifying another user's team", UnauthorizedTeamAccessError,
                      lambda: service.add_player(team_id, wks[1], 2))
    finally:
        if match_id is not None:
            match_dao.delete_match(match_id)  # cascades teams/team_players
        for pid in player_ids:
            player_dao.delete_player(pid)
        print(f"      cleaned up service data (match={match_id}, players={len(player_ids)})")


def main() -> int:
    print("Phase 4 team tests")
    print("=" * 60)

    client = httpx.Client(base_url=BASE_URL, timeout=15.0)
    try:
        client.get("/")
    except httpx.HTTPError as exc:
        print(f"Cannot reach {BASE_URL}: {type(exc).__name__}: {exc}")
        print("Start the server first: uvicorn main:app --port 8000")
        return 2
    finally:
        client.close()

    api_part()
    service_part()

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
