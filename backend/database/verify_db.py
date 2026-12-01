"""Phase 2 database verification script.

Runs the schema / constraint / foreign-key / seed tests required by the
Phase 2 plan directly against the configured Supabase database.

Usage:
    cd backend
    venv\\Scripts\\python database\\verify_db.py

Exit codes:
    0  all tests passed
    1  at least one test failed
    2  database not configured (SUPABASE_URL / SUPABASE_KEY missing)

Secrets are never printed.
"""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent

# Running a script that lives inside this package puts THIS folder on sys.path,
# which would shadow the installed `supabase` package with `database/supabase.py`
# (circular import). Drop it so imports resolve to the backend root instead.
sys.path = [p for p in sys.path if not p or Path(p).resolve() != SCRIPT_DIR]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from database.health import check_database, database_is_configured  # noqa: E402
from database.supabase import get_supabase  # noqa: E402

TABLES = [
    "users",
    "players",
    "matches",
    "fantasy_teams",
    "fantasy_team_players",
    "player_performance",
    "points",
    "predictions",
]

results: list[tuple[str, bool]] = []


def record(name: str, passed: bool) -> None:
    results.append((name, passed))
    print(f"  [{'PASS' if passed else 'FAIL'}] {name}")


def expect_success(name: str, fn) -> None:
    try:
        fn()
        record(name, True)
    except Exception as exc:  # noqa: BLE001
        print(f"      unexpected error: {type(exc).__name__}: {exc}")
        record(name, False)


def expect_failure(name: str, fn) -> None:
    try:
        fn()
    except Exception as exc:  # noqa: BLE001 - rejection is the expected outcome
        record(f"{name} (rejected: {type(exc).__name__})", True)
        return
    record(f"{name} (NOT rejected)", False)


def main() -> int:
    print("Phase 2 database verification")
    print("=" * 60)

    if not database_is_configured():
        print("Database not configured: set SUPABASE_URL and SUPABASE_KEY in backend/.env")
        return 2

    status = check_database()
    print(f"Connectivity: {status}")
    if status != "connected":
        print("Cannot continue verification without a working database connection.")
        return 2

    client = get_supabase()

    # --- 1. Schema + seed test: every table exists and is readable -----------
    print("\n1. Schema test (tables exist and are readable)")
    counts: dict[str, int | None] = {}
    for table in TABLES:
        try:
            res = client.table(table).select("*", count="exact").limit(1).execute()
            counts[table] = res.count
            record(f"table '{table}' readable", True)
        except Exception as exc:  # noqa: BLE001
            counts[table] = None
            print(f"      error: {type(exc).__name__}: {exc}")
            record(f"table '{table}' readable", False)

    # --- 2. Seed test --------------------------------------------------------
    print("\n2. Seed data test")
    record(f"users >= 2 (found {counts.get('users')})", (counts.get("users") or 0) >= 2)
    players = counts.get("players") or 0
    record(f"players 30-50 (found {players})", 30 <= players <= 50)
    matches = counts.get("matches") or 0
    record(f"matches 5-10 (found {matches})", 5 <= matches <= 10)
    perf = counts.get("player_performance") or 0
    record(f"performance >= 150 for ML (found {perf})", perf >= 150)

    # --- 3. Constraint tests -------------------------------------------------
    print("\n3. Constraint tests")

    expect_failure(
        "duplicate user email",
        lambda: client.table("users").insert(
            {"name": "Dup", "email": "user@example.com",
             "password_hash": "x", "user_type": "USER"}
        ).execute(),
    )
    expect_failure(
        "invalid user_type",
        lambda: client.table("users").insert(
            {"name": "Bad", "email": "bad-type@example.com",
             "password_hash": "x", "user_type": "SUPERUSER"}
        ).execute(),
    )
    expect_failure(
        "negative player price",
        lambda: client.table("players").insert(
            {"name": "Neg", "role": "Batsman", "price": -1, "country": "India"}
        ).execute(),
    )
    expect_failure(
        "invalid player role",
        lambda: client.table("players").insert(
            {"name": "Coach", "role": "Coach", "price": 8.0, "country": "India"}
        ).execute(),
    )
    expect_failure(
        "invalid match status",
        lambda: client.table("matches").insert(
            {"team_a": "A", "team_b": "B", "match_date": "2026-12-01T00:00:00Z",
             "status": "LIVE"}
        ).execute(),
    )
    # Use an UPCOMING match (no performance rows yet) so both FKs are valid
    # and only the CHECK constraint can reject the row.
    expect_failure(
        "negative runs",
        lambda: client.table("player_performance").insert(
            {"match_id": 6, "player_id": 1, "runs": -5, "wickets": 0,
             "catches": 0, "sixes": 0, "fantasy_points": 0}
        ).execute(),
    )
    expect_failure(
        "negative wickets",
        lambda: client.table("player_performance").insert(
            {"match_id": 6, "player_id": 1, "runs": 0, "wickets": -2,
             "catches": 0, "sixes": 0, "fantasy_points": 0}
        ).execute(),
    )
    expect_failure(
        "confidence > 100",
        lambda: client.table("predictions").insert(
            {"player_id": 1, "match_id": 6, "predicted_points": 50,
             "confidence": 150, "risk_level": "LOW", "model_version": "v0"}
        ).execute(),
    )
    expect_failure(
        "invalid risk_level",
        lambda: client.table("predictions").insert(
            {"player_id": 1, "match_id": 6, "predicted_points": 50,
             "confidence": 80, "risk_level": "CRITICAL", "model_version": "v0"}
        ).execute(),
    )

    # --- 4. Foreign key tests ------------------------------------------------
    print("\n4. Foreign key tests")
    expect_failure(
        "fantasy_teams invalid user_id",
        lambda: client.table("fantasy_teams").insert(
            {"user_id": 999999, "match_id": 6, "team_name": "FK Bad User"}
        ).execute(),
    )
    expect_failure(
        "fantasy_teams invalid match_id",
        lambda: client.table("fantasy_teams").insert(
            {"user_id": 1, "match_id": 999999, "team_name": "FK Bad Match"}
        ).execute(),
    )
    expect_failure(
        "predictions invalid player_id",
        lambda: client.table("predictions").insert(
            {"player_id": 999999, "match_id": 6, "predicted_points": 50,
             "confidence": 80, "risk_level": "LOW", "model_version": "v0"}
        ).execute(),
    )

    # --- 5. Relationship tests (valid inserts + duplicate rejection) ---------
    print("\n5. Relationship / uniqueness tests")
    team_id = None
    try:
        res = client.table("fantasy_teams").insert(
            {"user_id": 1, "match_id": 6, "team_name": "__verify_tmp__"}
        ).execute()
        team_id = res.data[0]["team_id"]
        record("create fantasy team referencing user + match", True)

        client.table("fantasy_team_players").insert(
            {"team_id": team_id, "player_id": 1, "is_captain": True}
        ).execute()
        record("associate player with team", True)

        expect_failure(
            "duplicate player in same team",
            lambda: client.table("fantasy_team_players").insert(
                {"team_id": team_id, "player_id": 1}
            ).execute(),
        )
    except Exception as exc:  # noqa: BLE001
        print(f"      unexpected error: {type(exc).__name__}: {exc}")
        record("create fantasy team referencing user + match", False)
    finally:
        if team_id is not None:
            # Deleting the team cascades to fantasy_team_players.
            client.table("fantasy_teams").delete().eq("team_id", team_id).execute()
            print(f"      cleaned up temporary team {team_id}")

    # --- Summary -------------------------------------------------------------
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
