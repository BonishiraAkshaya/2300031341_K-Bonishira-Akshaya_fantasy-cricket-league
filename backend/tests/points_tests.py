"""Phase 4 fantasy-points tests.

Part 1 checks the pure scoring formula (no database). Part 2 builds temporary
users / match / players / team / performances and drives ``PointsService`` so
that the captain multiplier, vice-captain multiplier, team total, persistence
and leaderboard ranking are verified against real rows.

All temporary records are removed again (deleting the match cascades to teams,
team players, performances and points).

Usage:
    cd backend
    venv\\Scripts\\python.exe tests\\points_tests.py
"""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

results: list[tuple[str, bool]] = []


def record(name: str, passed: bool, detail: str = "") -> None:
    results.append((name, passed))
    suffix = f"  ({detail})" if detail else ""
    print(f"  [{'PASS' if passed else 'FAIL'}] {name}{suffix}")


def scoring_part() -> None:
    print("\n1. Scoring formula (pure, no DB)")
    from config import settings  # noqa: E402
    from services import PointsService

    perf = {"runs": 50, "sixes": 3, "wickets": 2, "catches": 1}
    expected = (
        50 * settings.POINTS_PER_RUN
        + 3 * settings.POINTS_PER_SIX
        + 2 * settings.POINTS_PER_WICKET
        + 1 * settings.POINTS_PER_CATCH
    )
    got = PointsService.calculate_player_points(perf)
    record(f"player points == {expected}", got == expected, str(got))

    record("empty performance -> 0", PointsService.calculate_player_points(None) == 0.0)
    record(
        "all-zero performance -> 0",
        PointsService.calculate_player_points(
            {"runs": 0, "sixes": 0, "wickets": 0, "catches": 0}
        )
        == 0.0,
    )


def db_part() -> None:
    print("\n2. Team points and leaderboard (PointsService + DAOs)")
    from config import settings  # noqa: E402
    from dao import MatchDAO, PerformanceDAO, PlayerDAO, PointsDAO, TeamDAO, UserDAO  # noqa: E402
    from services import PointsService, TeamService

    user_dao = UserDAO()
    match_dao = MatchDAO()
    player_dao = PlayerDAO()
    team_dao = TeamDAO()
    performance_dao = PerformanceDAO()
    points_dao = PointsDAO()

    team_service = TeamService(team_dao=team_dao, player_dao=player_dao)
    points_service = PointsService(
        team_dao=team_dao,
        performance_dao=performance_dao,
        points_dao=points_dao,
        user_dao=user_dao,
    )

    user_ids: list[int] = []
    player_ids: list[int] = []
    match_id = None
    try:
        stamp = int(datetime.now(timezone.utc).timestamp())
        u1 = user_dao.create_user("Points A", f"phase4.pa.{stamp}@example.com", "x")
        u2 = user_dao.create_user("Points B", f"phase4.pb.{stamp}@example.com", "x")
        user_ids = [u1["user_id"], u2["user_id"]]

        # Team selection happens while the match is UPCOMING; scoring itself
        # does not depend on the match status.
        match = match_dao.create_match(
            "Points A", "Points B",
            (datetime.now(timezone.utc) + timedelta(days=2)).isoformat(),
            "UPCOMING",
        )
        match_id = match["match_id"]

        def make_player(name: str, role: str) -> int:
            row = player_dao.create_player(name, role, 6.0, "India")
            player_ids.append(row["player_id"])
            return row["player_id"]

        cap = make_player("Cap", "Batsman")
        vc = make_player("Vice", "Batsman")
        regular = make_player("Reg", "Bowler")

        team = team_service.create_team(u1["user_id"], "Points XI", match_id)
        team1 = team["team_id"]
        for pid in (cap, vc, regular):
            team_service.add_player(team1, pid, u1["user_id"])
        team_service.set_captain(team1, cap, u1["user_id"])
        team_service.set_vice_captain(team1, vc, u1["user_id"])

        # Deterministic performances.
        performance_dao.create_performance(match_id, cap, runs=50, sixes=3, wickets=2, catches=1)
        performance_dao.create_performance(match_id, vc, runs=30, sixes=1, wickets=0, catches=2)
        performance_dao.create_performance(match_id, regular, runs=10, sixes=0, wickets=1, catches=0)

        cap_base = points_service.calculate_player_points(
            performance_dao.get_player_match_performance(cap, match_id)
        )
        vc_base = points_service.calculate_player_points(
            performance_dao.get_player_match_performance(vc, match_id)
        )
        reg_base = points_service.calculate_player_points(
            performance_dao.get_player_match_performance(regular, match_id)
        )
        record("captain base points == 106", cap_base == 106.0, str(cap_base))
        record("vice-captain base points == 52", vc_base == 52.0, str(vc_base))
        record("regular base points == 30", reg_base == 30.0, str(reg_base))

        result = points_service.calculate_team_points(team1, match_id)
        by_player = {p["player_id"]: p for p in result["players"]}

        record(
            f"captain multiplier == {settings.CAPTAIN_MULTIPLIER}",
            by_player[cap]["multiplier"] == settings.CAPTAIN_MULTIPLIER,
            str(by_player[cap]["multiplier"]),
        )
        record(
            "captain awarded == 212 (base * 2)",
            by_player[cap]["points"] == round(106.0 * settings.CAPTAIN_MULTIPLIER, 2),
            str(by_player[cap]["points"]),
        )
        record(
            f"vice-captain multiplier == {settings.VICE_CAPTAIN_MULTIPLIER}",
            by_player[vc]["multiplier"] == settings.VICE_CAPTAIN_MULTIPLIER,
            str(by_player[vc]["multiplier"]),
        )
        record(
            "vice-captain awarded == 78 (base * 1.5)",
            by_player[vc]["points"] == round(52.0 * settings.VICE_CAPTAIN_MULTIPLIER, 2),
            str(by_player[vc]["points"]),
        )
        record("regular multiplier == 1.0", by_player[regular]["multiplier"] == 1.0)
        record("team total == 320", result["total_points"] == 320.0, str(result["total_points"]))

        # Persistence via PointsDAO.
        stored = points_service.store_team_points(team1, match_id)
        saved = points_dao.get_team_match_points(team1, match_id)
        record("store_team_points persists 320", saved is not None and saved["total_points"] == 320.0,
               str(saved))
        # Storing again updates the same record instead of duplicating.
        points_service.store_team_points(team1, match_id)
        records = points_dao.get_points_by_team(team1)
        record("re-storing updates, no duplicate row", len(records) == 1, f"rows={len(records)}")
        assert stored["record"] is not None

        # Leaderboard: a higher team, plus a tie with team1.
        team2 = team_dao.create_team(u2["user_id"], match_id, "Higher XI")["team_id"]
        team3 = team_dao.create_team(u2["user_id"], match_id, "Tie XI")["team_id"]
        points_dao.create_points(team2, match_id, 500.0)
        points_dao.create_points(team3, match_id, 320.0)

        board = points_service.get_leaderboard(match_id)
        order = [e["total_points"] for e in board]
        record("leaderboard sorted descending", order == sorted(order, reverse=True), str(order))
        record("leaderboard top is 500 -> rank 1",
               board[0]["total_points"] == 500.0 and board[0]["rank"] == 1)
        record("tie at 320 shares rank 2",
               board[1]["rank"] == 2 and board[2]["rank"] == 2
               and board[1]["total_points"] == 320.0 and board[2]["total_points"] == 320.0,
               str([(e["rank"], e["total_points"]) for e in board]))
        record("entries expose team and user info",
               all(e["team_name"] and e["user_name"] for e in board))
        record("team1 (320) ranked on the board",
               any(e["team_id"] == team1 and e["rank"] == 2 for e in board))

        # Persisted ranks.
        points_service.recalculate_match_ranks(match_id)
        reranked = points_dao.get_points_by_match(match_id)
        by_team = {r["team_id"]: r["rank"] for r in reranked}
        record("recalculate_match_ranks persists ranks",
               by_team.get(team2) == 1 and by_team.get(team1) == 2 and by_team.get(team3) == 2,
               str(by_team))
    finally:
        if match_id is not None:
            match_dao.delete_match(match_id)  # cascades teams/players/perf/points
        for pid in player_ids:
            player_dao.delete_player(pid)
        for uid in user_ids:
            user_dao.delete_user(uid)
        print(f"      cleaned up points data (match={match_id}, players={len(player_ids)})")


def main() -> int:
    print("Phase 4 points tests")
    print("=" * 60)
    scoring_part()
    db_part()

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
