"""Phase 6 AI fantasy-team recommendation tests.

Part 1 (no DB): the pure recommendation logic in ``ai/recommender.py`` -- player
                scoring, building a valid XI under team size / budget / role
                limits, the constraint edge cases, and captain/vice-captain
                selection.
Part 2 (HTTP):  ``POST /api/ai/recommend-team`` against the running server --
                authentication, the full response contract, the fantasy rules
                and the error cases.

The recommendation never writes to the database (it only returns a suggestion),
so the only temporary row created here is a throwaway user account, which is
deleted again. Seed data is left untouched.

Usage:
    cd backend
    venv\\Scripts\\python.exe tests\\recommendation_tests.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

BASE_URL = "http://127.0.0.1:8000"
RISK_LEVELS = {"LOW", "MEDIUM", "HIGH"}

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


def _candidate(
    player_id: int,
    role: str,
    price: float,
    points: float,
    risk: str = "LOW",
    form: float | None = None,
    consistency: float = 0.8,
) -> dict:
    """Build one synthetic evaluated-player dict (shape matches AIService)."""
    return {
        "player_id": player_id,
        "name": f"P{player_id}",
        "role": role,
        "price": price,
        "predicted_points": points,
        "risk_level": risk,
        "recent_average_points": points if form is None else form,
        "consistency_score": consistency,
        "matches_played": 5,
    }


def _valid_pool() -> list[dict]:
    """A pool with enough players per role to build a valid XI."""
    pool: list[dict] = []
    pid = 1
    # (role, count, base price, base points)
    plan = [
        ("Wicket-Keeper", 3, 8.0, 30.0),
        ("Batsman", 7, 9.0, 45.0),
        ("All-Rounder", 6, 8.5, 38.0),
        ("Bowler", 7, 8.0, 40.0),
    ]
    for role, count, base_price, base_points in plan:
        for i in range(count):
            pool.append(
                _candidate(
                    pid,
                    role,
                    base_price + i * 0.3,
                    base_points - i * 2.5,
                    risk="LOW" if i % 3 else "MEDIUM",
                    consistency=0.9 - (i % 3) * 0.1,
                )
            )
            pid += 1
    return pool


def _is_valid_selection(selected: list[dict], budget: float) -> tuple[bool, str]:
    """Check an XI against the config rules; return ``(valid, detail)``."""
    from config import settings

    if len(selected) != settings.TEAM_SIZE:
        return False, f"size={len(selected)}"
    total = round(sum(p["price"] for p in selected), 2)
    if total > budget + 1e-9:
        return False, f"cost={total}"
    counts: dict[str, int] = {role: 0 for role in settings.ROLE_LIMITS}
    for p in selected:
        counts[p["role"]] = counts.get(p["role"], 0) + 1
    for role, (minimum, maximum) in settings.ROLE_LIMITS.items():
        if not (minimum <= counts.get(role, 0) <= maximum):
            return False, f"{role}={counts.get(role, 0)}"
    if len({p["player_id"] for p in selected}) != len(selected):
        return False, "duplicates"
    return True, f"cost={total} roles={counts}"


def recommender_part() -> None:
    print("\n1. Recommendation logic (no DB)")
    from ai import recommender
    from config import settings
    from exceptions import InsufficientPlayersError
    from services.team_service import TeamService

    pool = _valid_pool()

    # --- scoring ---------------------------------------------------------
    scored = recommender.score_candidates(pool)
    record("score_candidates returns a score for every candidate",
           len(scored) == len(pool) and all("recommendation_score" in c for c in scored))
    record("recommendation_score is within [0, 100]",
           all(0.0 <= c["recommendation_score"] <= 100.0 for c in scored))
    record("every player gets a non-empty reason",
           all(c["reason"] for c in scored))

    base = _candidate(900, "Batsman", 9.0, 30.0)
    high = _candidate(901, "Batsman", 9.0, 60.0)
    pair = recommender.score_candidates([base, high])
    by_id = {c["player_id"]: c for c in pair}
    record("higher predicted points -> higher score (all else equal)",
           by_id[901]["recommendation_score"] > by_id[900]["recommendation_score"],
           f"{by_id[901]['recommendation_score']} > {by_id[900]['recommendation_score']}")

    risky = recommender.score_candidates(
        [_candidate(902, "Batsman", 9.0, 50.0, risk="HIGH")]
    )[0]
    safe = recommender.score_candidates(
        [_candidate(903, "Batsman", 9.0, 50.0, risk="LOW")]
    )[0]
    record("risk reduces the score but does not remove the player",
           0 < risky["recommendation_score"] < safe["recommendation_score"],
           f"high={risky['recommendation_score']} low={safe['recommendation_score']}")

    # --- building the XI -------------------------------------------------
    xi = recommender.build_xi(scored)
    valid, detail = _is_valid_selection(xi, settings.FANTASY_BUDGET)
    record("build_xi returns exactly the configured team size",
           len(xi) == settings.TEAM_SIZE, f"size={len(xi)}")
    record("built XI satisfies size / budget / role limits / no duplicates",
           valid, detail)
    record("built XI has no duplicate players",
           len({p["player_id"] for p in xi}) == len(xi))

    # --- validation via TeamService (single source of truth) -------------
    report = TeamService.validate_selection(
        [
            {
                "player_id": p["player_id"],
                "name": p["name"],
                "role": p["role"],
                "price": p["price"],
                "is_captain": i == 0,
                "is_vice_captain": i == 1,
            }
            for i, p in enumerate(xi)
        ]
    )
    record("built XI passes TeamService.validate_selection", report["valid"],
           "; ".join(report["errors"]))

    # --- captain / vice-captain -----------------------------------------
    captain, vice, cap_reason, vc_reason = recommender.choose_captain_vice(xi)
    xi_ids = {p["player_id"] for p in xi}
    record("captain is one of the recommended XI", captain["player_id"] in xi_ids)
    record("vice-captain is one of the recommended XI", vice["player_id"] in xi_ids)
    record("captain and vice-captain are different players",
           captain["player_id"] != vice["player_id"])
    record("captain has the highest predicted points in the XI",
           captain["predicted_points"] == max(p["predicted_points"] for p in xi),
           f"captain={captain['predicted_points']}")
    record("captain reason and vice-captain reason are provided",
           bool(cap_reason) and bool(vc_reason))

    # --- overall risk -----------------------------------------------------
    level = recommender.overall_risk(xi)
    record("overall_risk returns a valid level", level in RISK_LEVELS, level)
    all_high = recommender.overall_risk(
        [_candidate(1000 + i, "Batsman", 9.0, 40.0, risk="HIGH") for i in range(11)]
    )
    record("an all-high-risk XI is rated HIGH", all_high == "HIGH", all_high)
    all_low = recommender.overall_risk(
        [_candidate(1100 + i, "Batsman", 9.0, 40.0, risk="LOW") for i in range(11)]
    )
    record("an all-low-risk XI is rated LOW", all_low == "LOW", all_low)

    # --- constraint edge cases -------------------------------------------
    # Budget pressure: high scorers are expensive, but cheap players exist, so a
    # valid in-budget XI must be assembled rather than just taking the top 11.
    from config import settings as st

    pressured: list[dict] = []
    pid = 1
    for role, cheap_n, exp_n in (
        ("Wicket-Keeper", 2, 2),
        ("Batsman", 4, 4),
        ("All-Rounder", 3, 3),
        ("Bowler", 4, 4),
    ):
        for _ in range(cheap_n):  # cheap, low score
            pressured.append(_candidate(pid, role, 6.0, 20.0, risk="LOW"))
            pid += 1
        for _ in range(exp_n):  # expensive, high score
            pressured.append(_candidate(pid, role, 9.5, 55.0, risk="LOW"))
            pid += 1
    pressured_xi = recommender.build_xi(recommender.score_candidates(pressured))
    pv, pd = _is_valid_selection(pressured_xi, st.FANTASY_BUDGET)
    record("budget pressure still yields a valid, in-budget XI", pv, pd)

    # Impossible budget: the cheapest 11 exceed the budget.
    expensive = []
    pid = 1
    for role, count in (("Wicket-Keeper", 2), ("Batsman", 3), ("All-Rounder", 2), ("Bowler", 4)):
        for _ in range(count):
            expensive.append(_candidate(pid, role, 10.0, 40.0))
            pid += 1
    expect_raises("cheapest possible XI exceeds the budget -> insuff. players error",
                  InsufficientPlayersError,
                  lambda: recommender.build_xi(recommender.score_candidates(expensive)))

    # Missing a whole role -> cannot satisfy the role minimum.
    missing_role = []
    pid = 1
    for role, count in (("Batsman", 4), ("All-Rounder", 2), ("Bowler", 5)):
        for _ in range(count):
            missing_role.append(_candidate(pid, role, 8.0, 40.0))
            pid += 1
    expect_raises("no wicket-keeper available -> insuff. players error",
                  InsufficientPlayersError,
                  lambda: recommender.build_xi(recommender.score_candidates(missing_role)))

    # Empty pool.
    expect_raises("empty pool -> insuff. players error",
                  InsufficientPlayersError,
                  lambda: recommender.build_xi([]))


def api_part() -> None:
    print("\n2. Recommendation endpoint (HTTP)")
    client = httpx.Client(base_url=BASE_URL, timeout=30.0)
    try:
        client.get("/")
    except httpx.HTTPError as exc:
        record("server reachable", False, f"{type(exc).__name__}: {exc}")
        client.close()
        return

    created_user_id: int | None = None
    try:
        # --- auth required ------------------------------------------------
        unauth = client.post("/api/ai/recommend-team", json={"match_id": 1})
        record("POST /api/ai/recommend-team without auth -> 401",
               unauth.status_code == 401, str(unauth.status_code))

        # --- temp user -----------------------------------------------------
        stamp = int(time.time())
        email = f"phase6.rec.{stamp}@example.com"
        r = client.post("/api/auth/register",
                        json={"name": "Phase6 Rec", "email": email, "password": "Secret123"})
        created_user_id = r.json().get("user_id") if r.status_code == 201 else None
        r = client.post("/api/auth/login", json={"email": email, "password": "Secret123"})
        token = r.json().get("access_token") if r.status_code == 200 else None
        record("temporary user registered and logged in", token is not None)
        headers = {"Authorization": f"Bearer {token}"}

        # --- pick matches --------------------------------------------------
        matches = client.get("/api/matches").json()
        upcoming = next((m for m in matches if m["status"] == "UPCOMING"), None)
        completed = next((m for m in matches if m["status"] == "COMPLETED"), None)
        record("seed data has an UPCOMING match", upcoming is not None)

        # --- happy path ----------------------------------------------------
        r = client.post("/api/ai/recommend-team",
                        json={"match_id": upcoming["match_id"]}, headers=headers)
        body = r.json() if r.status_code == 200 else {}
        record("POST /api/ai/recommend-team -> 200", r.status_code == 200, str(r.status_code))

        players = body.get("players", [])
        record("response contains exactly 11 players", len(players) == 11, f"n={len(players)}")

        ids = [p["player_id"] for p in players]
        record("no duplicate players in the recommendation", len(set(ids)) == len(ids))

        expected_fields = {"player_id", "name", "role", "price", "predicted_points",
                           "risk_level", "recommendation_score", "reason"}
        record("every player has the documented fields",
               all(expected_fields <= set(p.keys()) for p in players))

        record("predicted points are present and non-negative",
               all(isinstance(p["predicted_points"], (int, float)) and p["predicted_points"] >= 0
                   for p in players))
        record("risk_level values are valid",
               all(p["risk_level"] in RISK_LEVELS for p in players))
        record("recommendation_score is present and in [0, 100]",
               all(0 <= p["recommendation_score"] <= 100 for p in players))
        record("every selected player has a reason",
               all(isinstance(p["reason"], str) and p["reason"] for p in players))

        # --- budget / roles -------------------------------------------------
        from config import settings

        total_cost = body.get("total_cost")
        remaining = body.get("remaining_budget")
        record("total_cost is within the configured budget",
               isinstance(total_cost, (int, float)) and total_cost <= settings.FANTASY_BUDGET + 1e-9,
               f"cost={total_cost} budget={settings.FANTASY_BUDGET}")
        record("remaining_budget is budget - total_cost",
               abs((remaining + total_cost) - settings.FANTASY_BUDGET) < 0.01,
               f"remaining={remaining}")

        role_counts: dict[str, int] = {}
        for p in players:
            role_counts[p["role"]] = role_counts.get(p["role"], 0) + 1
        roles_ok = all(
            minimum <= role_counts.get(role, 0) <= maximum
            for role, (minimum, maximum) in settings.ROLE_LIMITS.items()
        )
        record("role limits are respected", roles_ok, str(role_counts))
        record("role_summary is returned and consistent",
               body.get("role_summary") == role_counts, str(body.get("role_summary")))

        # --- captain / vice-captain ----------------------------------------
        cap = body.get("captain_id")
        vc = body.get("vice_captain_id")
        record("captain is in the recommended XI", cap in ids)
        record("vice-captain is in the recommended XI", vc in ids)
        record("captain and vice-captain differ", cap != vc)
        record("captain_reason and vice_captain_reason are provided",
               bool(body.get("captain_reason")) and bool(body.get("vice_captain_reason")))

        # --- summary -------------------------------------------------------
        record("predicted_total_points is present and positive",
               isinstance(body.get("predicted_total_points"), (int, float))
               and body["predicted_total_points"] > 0,
               str(body.get("predicted_total_points")))
        record("overall_risk is a valid level", body.get("overall_risk") in RISK_LEVELS,
               str(body.get("overall_risk")))
        record("a team explanation is returned",
               isinstance(body.get("explanation"), str) and len(body["explanation"]) > 20)
        record("match_id echoes the request", body.get("match_id") == upcoming["match_id"])

        # --- errors --------------------------------------------------------
        r = client.post("/api/ai/recommend-team", json={"match_id": 99999999}, headers=headers)
        record("invalid match id -> 404", r.status_code == 404, str(r.status_code))

        if completed is not None:
            r = client.post("/api/ai/recommend-team",
                            json={"match_id": completed["match_id"]}, headers=headers)
            record("completed match -> 400 (not open for selection)",
                   r.status_code == 400, str(r.status_code))

        r = client.post("/api/ai/recommend-team", json={"match_id": 0}, headers=headers)
        record("invalid payload (match_id <= 0) -> 422", r.status_code == 422, str(r.status_code))
        r = client.post("/api/ai/recommend-team", json={}, headers=headers)
        record("missing match_id -> 422", r.status_code == 422, str(r.status_code))

        # --- no team persisted ---------------------------------------------
        teams = client.get("/api/teams", headers=headers).json()
        record("recommendation did not persist a fantasy team for the user",
               isinstance(teams, list) and len(teams) == 0, f"teams={len(teams) if isinstance(teams, list) else 'n/a'}")

        # --- OpenAPI -------------------------------------------------------
        spec = client.get("/openapi.json").json().get("paths", {})
        record("OpenAPI registers /api/ai/recommend-team",
               "/api/ai/recommend-team" in spec)
    finally:
        if created_user_id is not None:
            from dao import UserDAO

            UserDAO().delete_user(created_user_id)
        print(f"      cleaned up Phase 6 test data (user={created_user_id})")
        client.close()


def main() -> int:
    print("Phase 6 AI fantasy-team recommendation tests")
    print("=" * 60)
    recommender_part()
    api_part()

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
