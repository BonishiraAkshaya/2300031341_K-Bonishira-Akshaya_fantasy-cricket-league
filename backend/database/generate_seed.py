"""Deterministic seed-data generator for the Fantasy Cricket League System.

Why a generator?
    The project must not depend on a live cricket API and must not present
    synthetic numbers as real statistics. Instead we generate clearly
    synthetic-but-realistic sample data with a fixed random seed so results
    are reproducible.

What it produces
    * data/players.csv
    * data/matches.csv
    * data/player_performance.csv
    * backend/database/sql/03_seed_data.sql   (authoritative insert script)

Scoring
    Fantasy points are computed with the SAME centralized configuration used
    by the backend (backend/config.py), so seed data and future runtime
    calculations can never drift apart:

        points = runs*POINTS_PER_RUN
               + sixes*POINTS_PER_SIX
               + wickets*POINTS_PER_WICKET
               + catches*POINTS_PER_CATCH

    (config.POINTS_PER_FOUR exists, but the original dataset has no "fours"
    column, so it is intentionally not used -- we do not invent DB fields.)

Run:
    cd backend
    venv\\Scripts\\python database\\generate_seed.py
"""

from __future__ import annotations

import csv
import random
import sys
from pathlib import Path

# Make `config` importable when run directly from the backend folder.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from config import settings  # noqa: E402

from passlib.context import CryptContext  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"
SQL_DIR = Path(__file__).resolve().parent / "sql"

RNG_SEED = 42
NUM_PLAYERS = 40
NUM_COMPLETED_MATCHES = 5
NUM_UPCOMING_MATCHES = 3

ROLE_COUNTS = {
    "Batsman": 12,
    "Bowler": 10,
    "All-Rounder": 10,
    "Wicket-Keeper": 8,
}

FIRST_NAMES = [
    "Aarav", "Rohan", "Kabir", "Vihaan", "Ishaan", "Aditya", "Arjun", "Dev",
    "Liam", "Noah", "Ethan", "Oliver", "Jack", "Harry", "James", "Mason",
    "Tom", "Ben", "Sam", "Leo", "Marco", "Diego", "Kiran", "Nikhil",
    "Faisal", "Imran", "Zane", "Tariq", "Dinesh", "Sanjay", "Ravi", "Yusuf",
    "Owen", "Caleb", "Ryan", "Nathan", "Farhan", "Vikram", "Manoj", "Suresh",
]

LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Reddy", "Nair", "Iyer", "Kohli", "Rao",
    "Smith", "Taylor", "Wilson", "Brown", "Walker", "Hughes", "Marsh",
    "Bell", "Cook", "Dawson", "Fraser", "Grant", "Silva", "Perera",
    "Fernando", "Jayasuriya", "Khan", "Malik", "Ahmed", "Raza", "Hussain",
    "Bravo", "Pollard", "Charles", "Boucher", "Miller", "Steyn", "Ngidi",
    "Boult", "Southee", "Latham", "Astle",
]

COUNTRIES = [
    "India", "Australia", "England", "South Africa",
    "New Zealand", "Pakistan", "Sri Lanka", "West Indies",
]

PRICE_RANGE = {
    "Batsman": (7.5, 10.0),
    "Bowler": (6.5, 9.5),
    "All-Rounder": (7.0, 10.0),
    "Wicket-Keeper": (6.5, 9.0),
}

FICTIONAL_TEAMS = [
    "Mumbai Mavericks", "Delhi Dynamos", "Chennai Chargers", "Kolkata Kings",
    "Bengaluru Blasters", "Hyderabad Hurricanes", "Punjab Pumas", "Jaipur Jaguars",
    "Ahmedabad Avengers", "Lucknow Lions", "Pune Pioneers", "Goa Gladiators",
    "Vizag Vipers", "Surat Stallions", "Nagpur Nighthawks", "Indore Invincibles",
]

VENUES = [
    "National Stadium", "Harbour Oval", "Riverside Ground", "Central Park Arena",
    "Coastal Stadium", "Hilltop Ground",
]

# Completed matches (match_date in the past relative to project "today").
COMPLETED_DATES = [
    "2026-11-02 14:00:00+00", "2026-11-06 14:00:00+00", "2026-11-10 14:00:00+00",
    "2026-11-15 14:00:00+00", "2026-11-20 14:00:00+00",
]
UPCOMING_DATES = [
    "2026-12-06 14:00:00+00", "2026-12-09 14:00:00+00", "2026-12-13 14:00:00+00",
]


def clamp(value: float, low: int, high: int) -> int:
    return max(low, min(high, int(round(value))))


def fantasy_points(runs: int, wickets: int, catches: int, sixes: int) -> float:
    """Compute fantasy points using the centralized backend scoring config."""
    return round(
        runs * settings.POINTS_PER_RUN
        + sixes * settings.POINTS_PER_SIX
        + wickets * settings.POINTS_PER_WICKET
        + catches * settings.POINTS_PER_CATCH,
        2,
    )


def build_players(rng: random.Random) -> list[dict]:
    players: list[dict] = []
    used_names: set[str] = set()
    player_id = 0

    for role, count in ROLE_COUNTS.items():
        low, high = PRICE_RANGE[role]
        for _ in range(count):
            # Build a unique synthetic name.
            while True:
                name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
                if name not in used_names:
                    used_names.add(name)
                    break
            player_id += 1
            price = round(rng.uniform(low, high) * 2) / 2  # nearest 0.5
            players.append(
                {
                    "player_id": player_id,
                    "name": name,
                    "role": role,
                    "price": price,
                    "country": rng.choice(COUNTRIES),
                    # hidden per-player skill used to correlate performances
                    "skill": rng.uniform(0.6, 1.45),
                }
            )
    return players


def build_matches(rng: random.Random) -> list[dict]:
    matches: list[dict] = []
    team_pool = FICTIONAL_TEAMS[:]
    rng.shuffle(team_pool)

    match_id = 0
    for date in COMPLETED_DATES:
        match_id += 1
        team_a = team_pool.pop()
        team_b = team_pool.pop()
        matches.append(
            {
                "match_id": match_id,
                "team_a": team_a,
                "team_b": team_b,
                "match_date": date,
                "status": "COMPLETED",
                "venue": rng.choice(VENUES),
            }
        )
    for date in UPCOMING_DATES:
        match_id += 1
        team_a = team_pool.pop()
        team_b = team_pool.pop()
        matches.append(
            {
                "match_id": match_id,
                "team_a": team_a,
                "team_b": team_b,
                "match_date": date,
                "status": "UPCOMING",
                "venue": rng.choice(VENUES),
            }
        )
    return matches


def build_performance(rng: random.Random, players: list[dict], matches: list[dict]) -> list[dict]:
    records: list[dict] = []
    completed = [m for m in matches if m["status"] == "COMPLETED"]

    for match in completed:
        for player in players:
            skill = player["skill"]
            role = player["role"]

            if role == "Batsman":
                runs = clamp(rng.gauss(38 * skill, 15), 0, 120)
                sixes = clamp(runs / 25 + rng.gauss(0, 0.5), 0, 6)
                wickets = 0
                catches = clamp(rng.gauss(0.6 * skill, 0.7), 0, 3)
            elif role == "Bowler":
                runs = clamp(rng.gauss(8 * skill, 7), 0, 45)
                sixes = clamp(rng.gauss(0.2, 0.4), 0, 2)
                wickets = clamp(rng.gauss(1.7 * skill, 1.0), 0, 5)
                catches = clamp(rng.gauss(0.5 * skill, 0.6), 0, 2)
            elif role == "All-Rounder":
                runs = clamp(rng.gauss(25 * skill, 12), 0, 90)
                sixes = clamp(runs / 22 + rng.gauss(0, 0.5), 0, 5)
                wickets = clamp(rng.gauss(1.2 * skill, 0.9), 0, 4)
                catches = clamp(rng.gauss(0.7 * skill, 0.7), 0, 3)
            else:  # Wicket-Keeper
                runs = clamp(rng.gauss(28 * skill, 14), 0, 100)
                sixes = clamp(runs / 25 + rng.gauss(0, 0.5), 0, 5)
                wickets = 0
                catches = clamp(rng.gauss(2.0 * skill, 1.0), 0, 6)

            records.append(
                {
                    "match_id": match["match_id"],
                    "player_id": player["player_id"],
                    "runs": runs,
                    "wickets": wickets,
                    "catches": catches,
                    "sixes": sixes,
                    "fantasy_points": fantasy_points(runs, wickets, catches, sixes),
                }
            )
    return records


def sql_str(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: row[key] for key in fieldnames})


def build_users_sql(rng: random.Random) -> str:
    """Two demo accounts (one USER, one ADMIN) with bcrypt-hashed passwords."""
    pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
    user_hash = pwd.hash("user123")
    admin_hash = pwd.hash("admin123")
    return (
        "-- Demo accounts (passwords are bcrypt-hashed; plain text shown only for testing)\n"
        "--   USER  : user@example.com  / user123\n"
        "--   ADMIN : admin@example.com / admin123\n"
        "insert into users (user_id, name, email, password_hash, user_type) values\n"
        f"    (1, {sql_str('Demo User')},  {sql_str('user@example.com')},  {sql_str(user_hash)},  'USER'),\n"
        f"    (2, {sql_str('Admin User')}, {sql_str('admin@example.com')}, {sql_str(admin_hash)}, 'ADMIN');\n"
    )


def main() -> None:
    rng = random.Random(RNG_SEED)

    users_sql = build_users_sql(rng)
    players = build_players(rng)
    matches = build_matches(rng)
    performance = build_performance(rng, players, matches)

    # --- CSV exports (used later by the ML phase) ---
    write_csv(
        DATA_DIR / "players.csv",
        players,
        ["player_id", "name", "role", "price", "country"],
    )
    write_csv(
        DATA_DIR / "matches.csv",
        matches,
        ["match_id", "team_a", "team_b", "match_date", "status", "venue"],
    )
    write_csv(
        DATA_DIR / "player_performance.csv",
        performance,
        ["match_id", "player_id", "runs", "wickets", "catches", "sixes", "fantasy_points"],
    )

    # --- SQL insert script ---
    lines: list[str] = []
    lines.append("-- =============================================================================")
    lines.append("-- AI-Powered Fantasy Cricket League System")
    lines.append("-- 03_seed_data.sql  --  AUTO-GENERATED by database/generate_seed.py")
    lines.append("-- -----------------------------------------------------------------------------")
    lines.append("-- Synthetic sample data (no live cricket API). Deterministic (seed=42).")
    lines.append("-- Fantasy points use the centralized scoring config in backend/config.py.")
    lines.append("-- Run after 01_schema.sql and 02_indexes.sql.")
    lines.append("-- =============================================================================")
    lines.append("")
    lines.append(users_sql)

    lines.append("")
    lines.append("insert into players (player_id, name, role, price, country) values")
    player_values = [
        f"    ({p['player_id']}, {sql_str(p['name'])}, {sql_str(p['role'])}, "
        f"{p['price']:.1f}, {sql_str(p['country'])})"
        for p in players
    ]
    lines.append(",\n".join(player_values) + ";")

    lines.append("")
    lines.append("insert into matches (match_id, team_a, team_b, match_date, status, venue) values")
    match_values = [
        f"    ({m['match_id']}, {sql_str(m['team_a'])}, {sql_str(m['team_b'])}, "
        f"{sql_str(m['match_date'])}, {sql_str(m['status'])}, {sql_str(m['venue'])})"
        for m in matches
    ]
    lines.append(",\n".join(match_values) + ";")

    lines.append("")
    lines.append(
        "insert into player_performance "
        "(match_id, player_id, runs, wickets, catches, sixes, fantasy_points) values"
    )
    performance_values = [
        f"    ({r['match_id']}, {r['player_id']}, {r['runs']}, {r['wickets']}, "
        f"{r['catches']}, {r['sixes']}, {r['fantasy_points']:.2f})"
        for r in performance
    ]
    lines.append(",\n".join(performance_values) + ";")

    lines.append("")
    lines.append("-- Keep identity sequences in sync after explicit-id inserts.")
    lines.append("select setval(pg_get_serial_sequence('users', 'user_id'), (select max(user_id) from users));")
    lines.append("select setval(pg_get_serial_sequence('players', 'player_id'), (select max(player_id) from players));")
    lines.append("select setval(pg_get_serial_sequence('matches', 'match_id'), (select max(match_id) from matches));")
    lines.append("")

    SQL_DIR.mkdir(parents=True, exist_ok=True)
    (SQL_DIR / "03_seed_data.sql").write_text("\n".join(lines), encoding="utf-8")

    # --- Console summary (no secrets) ---
    print("Seed generation complete.")
    print(f"  users              : 2")
    print(f"  players            : {len(players)}")
    print(f"  matches            : {len(matches)} "
          f"({NUM_COMPLETED_MATCHES} completed, {NUM_UPCOMING_MATCHES} upcoming)")
    print(f"  player_performance : {len(performance)}")
    print(f"  -> {DATA_DIR / 'players.csv'}")
    print(f"  -> {DATA_DIR / 'matches.csv'}")
    print(f"  -> {DATA_DIR / 'player_performance.csv'}")
    print(f"  -> {SQL_DIR / '03_seed_data.sql'}")


if __name__ == "__main__":
    main()
