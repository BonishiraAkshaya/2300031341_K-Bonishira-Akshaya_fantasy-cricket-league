"""Phase 3 DAO verification script.

Exercises every DAO class against the configured Supabase database using the
seeded data where possible. Any temporary rows it creates are removed again so
the seed data is not polluted.

Usage:
    cd backend
    venv\\Scripts\\python tests\\dao_tests.py

Exit codes:
    0  all checks passed
    1  at least one check failed
    2  database not configured / not reachable

Secrets are never printed.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
SCRIPT_DIR = Path(__file__).resolve().parent

# Keep the backend root importable and avoid accidentally shadowing packages.
sys.path = [p for p in sys.path if not p or Path(p).resolve() != SCRIPT_DIR]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from dao import (  # noqa: E402
    MatchDAO,
    PerformanceDAO,
    PlayerDAO,
    PointsDAO,
    PredictionDAO,
    TeamDAO,
    UserDAO,
)
from dao.exceptions import DuplicateRecordError, ForeignKeyViolationError  # noqa: E402
from database.health import check_database, database_is_configured  # noqa: E402

results: list[tuple[str, bool]] = []


def record(name: str, passed: bool, detail: str = "") -> None:
    results.append((name, passed))
    suffix = f"  ({detail})" if detail else ""
    print(f"  [{'PASS' if passed else 'FAIL'}] {name}{suffix}")


def check(name: str, fn) -> None:
    """Run a check function; it should call ``record`` itself for sub-checks."""
    try:
        fn()
    except Exception as exc:  # noqa: BLE001
        print(f"      unexpected error: {type(exc).__name__}: {exc}")
        record(name, False)


def main() -> int:
    print("Phase 3 DAO verification")
    print("=" * 60)

    if not database_is_configured():
        print("Database not configured: set SUPABASE_URL and SUPABASE_KEY in backend/.env")
        return 2

    status = check_database()
    print(f"Connectivity: {status}")
    if status != "connected":
        print("Cannot continue without a working database connection.")
        return 2

    user_dao = UserDAO()
    player_dao = PlayerDAO()
    match_dao = MatchDAO()
    team_dao = TeamDAO()
    performance_dao = PerformanceDAO()
    points_dao = PointsDAO()
    prediction_dao = PredictionDAO()

    unique = str(int(time.time()))
    created: dict[str, int | None] = {"user": None, "team": None, "points": None,
                                      "prediction": None, "player": None}

    try:
        # --- User DAO --------------------------------------------------------
        print("\n1. User DAO")

        def user_tests() -> None:
            email = f"phase3.test.{unique}@example.com"
            user = user_dao.create_user("Phase3 Test", email, "hashed-value", "USER")
            assert user is not None, "create_user returned None"
            created["user"] = user["user_id"]
            record("create user", True, f"user_id={user['user_id']}")
            record("created user hides password_hash", "password_hash" not in user)

            fetched = user_dao.get_user_by_id(created["user"])
            record("get user by id", fetched is not None and fetched["email"] == email)

            by_email = user_dao.get_user_by_email(email)
            record("get user by email", by_email is not None)
            record(
                "email lookup returns password hash for auth",
                by_email is not None and "password_hash" in by_email,
            )

            record("missing user returns None", user_dao.get_user_by_id(99999999) is None)

            all_users = user_dao.get_all_users()
            record("get all users", len(all_users) >= 2, f"count={len(all_users)}")
            record("listed users hide password_hash",
                   all("password_hash" not in u for u in all_users))

            try:
                user_dao.create_user("Dup", "user@example.com", "x", "USER")
                record("duplicate email rejected", False, "no exception raised")
            except DuplicateRecordError:
                record("duplicate email rejected", True)

        check("User DAO block", user_tests)

        # --- Player DAO ------------------------------------------------------
        print("\n2. Player DAO")

        def player_tests() -> None:
            all_players = player_dao.get_all_players()
            record("get all players", len(all_players) >= 30, f"count={len(all_players)}")

            first = all_players[0]
            fetched = player_dao.get_player_by_id(first["player_id"])
            record("get player by id", fetched is not None
                   and fetched["player_id"] == first["player_id"])

            batsmen = player_dao.get_players_by_role("Batsman")
            record("filter players by role",
                   len(batsmen) > 0 and all(p["role"] == "Batsman" for p in batsmen),
                   f"count={len(batsmen)}")

            needle = first["name"].split()[0]
            matches = player_dao.search_players(needle)
            record("search players by name",
                   any(p["player_id"] == first["player_id"] for p in matches),
                   f"term='{needle}'")

            record("missing player returns None",
                   player_dao.get_player_by_id(99999999) is None)

            temp = player_dao.create_player(f"Phase3 Player {unique}", "Bowler", 8.5, "India")
            assert temp is not None, "create_player returned None"
            created["player"] = temp["player_id"]
            record("create player", True, f"player_id={temp['player_id']}")
            record("delete player", player_dao.delete_player(created["player"]) is True)
            created["player"] = None

        check("Player DAO block", player_tests)

        # --- Match DAO -------------------------------------------------------
        print("\n3. Match DAO")

        def match_tests() -> None:
            all_matches = match_dao.get_all_matches()
            record("get all matches", len(all_matches) >= 5, f"count={len(all_matches)}")

            upcoming = match_dao.get_upcoming_matches()
            record("get upcoming matches",
                   len(upcoming) > 0 and all(m["status"] == "UPCOMING" for m in upcoming),
                   f"count={len(upcoming)}")

            completed = match_dao.get_completed_matches()
            record("get completed matches",
                   len(completed) > 0 and all(m["status"] == "COMPLETED" for m in completed),
                   f"count={len(completed)}")

            fetched = match_dao.get_match_by_id(all_matches[0]["match_id"])
            record("get match by id", fetched is not None)
            record("missing match returns None",
                   match_dao.get_match_by_id(99999999) is None)

        check("Match DAO block", match_tests)

        # --- Team DAO --------------------------------------------------------
        print("\n4. Team DAO")

        def team_tests() -> None:
            assert created["user"] is not None, "team test needs the temp user"
            match_id = match_dao.get_upcoming_matches()[0]["match_id"]
            player_id = player_dao.get_all_players()[0]["player_id"]

            team = team_dao.create_team(created["user"], match_id, f"Phase3 Team {unique}")
            assert team is not None, "create_team returned None"
            created["team"] = team["team_id"]
            record("create team", True, f"team_id={team['team_id']}")

            fetched = team_dao.get_team_by_id(created["team"])
            record("retrieve team", fetched is not None
                   and fetched["team_name"] == f"Phase3 Team {unique}")

            record("get teams by user",
                   any(t["team_id"] == created["team"]
                       for t in team_dao.get_teams_by_user(created["user"])))

            record("get team by user and match",
                   (team_dao.get_team_by_user_and_match(created["user"], match_id) or {})
                   .get("team_id") == created["team"])

            record("team has no players initially",
                   team_dao.get_team_players(created["team"]) == [])

            added = team_dao.add_player_to_team(created["team"], player_id)
            record("add player to team", added is not None
                   and added["player_id"] == player_id)

            record("retrieve team players",
                   any(p["player_id"] == player_id
                       for p in team_dao.get_team_players(created["team"])))

            record("get team player",
                   team_dao.get_team_player(created["team"], player_id) is not None)

            record("remove player from team",
                   team_dao.remove_player_from_team(created["team"], player_id) is True)
            record("player removed",
                   team_dao.get_team_player(created["team"], player_id) is None)

            try:
                team_dao.create_team(99999999, match_id, "FK Bad User")
                record("invalid user foreign key rejected", False, "no exception raised")
            except ForeignKeyViolationError:
                record("invalid user foreign key rejected", True)

        check("Team DAO block", team_tests)

        # --- Performance DAO -------------------------------------------------
        print("\n5. Performance DAO")

        def performance_tests() -> None:
            match_perf = performance_dao.get_match_performance(1)
            record("get match performance", len(match_perf) > 0, f"count={len(match_perf)}")
            if match_perf:
                player_id = match_perf[0]["player_id"]
                pair = performance_dao.get_player_match_performance(player_id, 1)
                record("get player+match performance", pair is not None)

            player_perf = performance_dao.get_player_performance(1)
            record("get player performance", isinstance(player_perf, list),
                   f"count={len(player_perf)}")

            if match_perf:
                by_id = performance_dao.get_performance_by_id(match_perf[0]["id"])
                record("get performance by id", by_id is not None)

        check("Performance DAO block", performance_tests)

        # --- Points DAO ------------------------------------------------------
        print("\n6. Points DAO")

        def points_tests() -> None:
            assert created["team"] is not None, "points test needs the temp team"
            match_id = team_dao.get_team_by_id(created["team"])["match_id"]

            points = points_dao.create_points(created["team"], match_id, 120.5, 1)
            assert points is not None, "create_points returned None"
            created["points"] = points["id"]
            record("create points", True, f"id={points['id']}")

            record("get points by team",
                   any(p["id"] == created["points"]
                       for p in points_dao.get_points_by_team(created["team"])))

            record("get points by match",
                   any(p["id"] == created["points"]
                       for p in points_dao.get_points_by_match(match_id)))

            record("get team+match points",
                   (points_dao.get_team_match_points(created["team"], match_id) or {})
                   .get("id") == created["points"])

            updated = points_dao.update_points(created["points"], {"total_points": 150})
            record("update points", updated is not None
                   and float(updated["total_points"]) == 150)

            leaderboard = points_dao.get_leaderboard_data()
            record("get leaderboard data", isinstance(leaderboard, list)
                   and len(leaderboard) >= 1, f"count={len(leaderboard)}")
            record("leaderboard sorted desc",
                   all(float(leaderboard[i]["total_points"]) >= float(leaderboard[i + 1]["total_points"])
                       for i in range(len(leaderboard) - 1)))

        check("Points DAO block", points_tests)

        # --- Prediction DAO --------------------------------------------------
        print("\n7. Prediction DAO")

        def prediction_tests() -> None:
            match_id = match_dao.get_upcoming_matches()[0]["match_id"]
            player_id = player_dao.get_all_players()[0]["player_id"]

            pred = prediction_dao.create_prediction(
                player_id, match_id, 72.5, 85.0, "LOW", "phase3-test"
            )
            assert pred is not None, "create_prediction returned None"
            created["prediction"] = pred["prediction_id"]
            record("create prediction", True, f"prediction_id={pred['prediction_id']}")

            record("retrieve prediction by id",
                   prediction_dao.get_prediction_by_id(created["prediction"]) is not None)

            record("retrieve predictions by player",
                   any(p["prediction_id"] == created["prediction"]
                       for p in prediction_dao.get_predictions_by_player(player_id)))

            record("retrieve predictions by match",
                   any(p["prediction_id"] == created["prediction"]
                       for p in prediction_dao.get_predictions_by_match(match_id)))

            latest = prediction_dao.get_latest_prediction(player_id, match_id)
            record("get latest prediction", latest is not None)

            updated = prediction_dao.update_prediction(
                created["prediction"], {"confidence": 90.0}
            )
            record("update prediction", updated is not None
                   and float(updated["confidence"]) == 90)

        check("Prediction DAO block", prediction_tests)

    finally:
        # --- Cleanup: remove temporary rows (order matters for foreign keys) --
        print("\nCleanup")
        if created["prediction"] is not None:
            prediction_dao.delete_prediction(created["prediction"])
            print(f"      deleted temporary prediction {created['prediction']}")
        if created["points"] is not None:
            points_dao.delete_points(created["points"])
            print(f"      deleted temporary points {created['points']}")
        if created["team"] is not None:
            team_dao.delete_team(created["team"])
            print(f"      deleted temporary team {created['team']}")
        if created["player"] is not None:
            player_dao.delete_player(created["player"])
            print(f"      deleted temporary player {created['player']}")
        if created["user"] is not None:
            user_dao.delete_user(created["user"])
            print(f"      deleted temporary user {created['user']}")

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
