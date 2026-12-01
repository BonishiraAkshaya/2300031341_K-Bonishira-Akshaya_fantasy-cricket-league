# Database Design

**AI-Powered Fantasy Cricket League System** — Supabase PostgreSQL.

## 1. Purpose

The database stores everything the Fantasy Cricket League System needs: users,
players, matches, fantasy teams, team selections, player performance, fantasy
points/ranks, and AI predictions. It is the persistence layer of the
architecture:

```text
React -> FastAPI -> Service Layer -> DAO -> Supabase PostgreSQL
```

The original project's entities (`users`, `players`, `matches`,
`fantasy_teams`, `fantasy_team_players`, `player_performance`, `points`) are
preserved. One table, `predictions`, is added for the AI/ML enhancement.

## 2. Tables

| Table | Purpose |
|-------|---------|
| `users` | Application users (`USER` / `ADMIN`). |
| `players` | Cricket players used to build fantasy teams. |
| `matches` | Sample/stored matches (no live API). |
| `fantasy_teams` | A user's fantasy team for a match. |
| `fantasy_team_players` | Selected players per team + captain flags. |
| `player_performance` | Per-match player statistics and fantasy points. |
| `points` | Aggregated team points and rank per match. |
| `predictions` | **AI enhancement** — predicted points, confidence, risk. |

## 3. Columns, keys and constraints

### users
| Column | Type | Notes |
|--------|------|-------|
| `user_id` | bigint identity | **PK** |
| `name` | text not null | |
| `email` | text not null | **UNIQUE**, format check |
| `password_hash` | text not null | bcrypt hash (never plain text) |
| `user_type` | text not null default `USER` | CHECK in (`USER`,`ADMIN`) |
| `created_at` | timestamptz default now() | |

### players
| Column | Type | Notes |
|--------|------|-------|
| `player_id` | bigint identity | **PK** |
| `name` | text not null | |
| `role` | text not null | CHECK in (`Batsman`,`Bowler`,`All-Rounder`,`Wicket-Keeper`) |
| `price` | numeric(6,1) not null | CHECK `price > 0` |
| `country` | text not null | |
| `created_at` | timestamptz default now() | |

### matches
| Column | Type | Notes |
|--------|------|-------|
| `match_id` | bigint identity | **PK** |
| `team_a` / `team_b` | text not null | CHECK `team_a <> team_b` |
| `match_date` | timestamptz not null | |
| `status` | text not null default `UPCOMING` | CHECK in (`UPCOMING`,`COMPLETED`,`CANCELLED`) |
| `venue` | text | optional |
| `created_at` | timestamptz default now() | |

### fantasy_teams
| Column | Type | Notes |
|--------|------|-------|
| `team_id` | bigint identity | **PK** |
| `user_id` | bigint not null | **FK** → `users.user_id` |
| `match_id` | bigint not null | **FK** → `matches.match_id` |
| `team_name` | text not null | |
| `created_at` | timestamptz default now() | |

### fantasy_team_players
| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint identity | **PK** |
| `team_id` | bigint not null | **FK** → `fantasy_teams.team_id` |
| `player_id` | bigint not null | **FK** → `players.player_id` |
| `is_captain` | boolean not null default false | |
| `is_vice_captain` | boolean not null default false | |
| — | — | **UNIQUE**(`team_id`,`player_id`); CHECK captain ≠ vice-captain |

### player_performance
| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint identity | **PK** |
| `match_id` | bigint not null | **FK** → `matches.match_id` |
| `player_id` | bigint not null | **FK** → `players.player_id` |
| `runs` | integer not null default 0 | CHECK `>= 0` |
| `wickets` | integer not null default 0 | CHECK `>= 0` |
| `catches` | integer not null default 0 | CHECK `>= 0` |
| `sixes` | integer not null default 0 | CHECK `>= 0` |
| `fantasy_points` | numeric(8,2) not null default 0 | CHECK `>= 0` |
| — | — | **UNIQUE**(`match_id`,`player_id`) |

### points
| Column | Type | Notes |
|--------|------|-------|
| `id` | bigint identity | **PK** |
| `team_id` | bigint not null | **FK** → `fantasy_teams.team_id` |
| `match_id` | bigint not null | **FK** → `matches.match_id` |
| `total_points` | numeric(8,2) not null default 0 | CHECK `>= 0` |
| `rank` | integer | CHECK `rank > 0` when set |
| — | — | **UNIQUE**(`team_id`,`match_id`) |

### predictions (AI enhancement)
| Column | Type | Notes |
|--------|------|-------|
| `prediction_id` | bigint identity | **PK** |
| `player_id` | bigint not null | **FK** → `players.player_id` |
| `match_id` | bigint not null | **FK** → `matches.match_id` |
| `predicted_points` | numeric(8,2) not null | CHECK `>= 0` |
| `confidence` | numeric(5,2) not null | CHECK between 0 and 100 |
| `risk_level` | text not null | CHECK in (`LOW`,`MEDIUM`,`HIGH`) |
| `model_version` | text not null | e.g. `rf-v1` |
| `created_at` | timestamptz default now() | |

## 4. Relationships

```mermaid
erDiagram
    USERS ||--o{ FANTASY_TEAMS : creates
    MATCHES ||--o{ FANTASY_TEAMS : contains
    FANTASY_TEAMS ||--o{ FANTASY_TEAM_PLAYERS : contains
    PLAYERS ||--o{ FANTASY_TEAM_PLAYERS : selected
    MATCHES ||--o{ PLAYER_PERFORMANCE : has
    PLAYERS ||--o{ PLAYER_PERFORMANCE : produces
    FANTASY_TEAMS ||--o{ POINTS : earns
    MATCHES ||--o{ POINTS : generates
    PLAYERS ||--o{ PREDICTIONS : receives
    MATCHES ||--o{ PREDICTIONS : generates
```

## 5. Foreign key delete behaviour

| Relationship | ON DELETE | Why |
|---|---|---|
| `fantasy_teams.user_id → users` | CASCADE | A fantasy team is the user's own data; removing the user removes their teams. |
| `fantasy_teams.match_id → matches` | CASCADE | A team without its match is meaningless. |
| `fantasy_team_players.team_id → fantasy_teams` | CASCADE | A team's roster is a child of the team; deleting the team removes its selections. |
| `fantasy_team_players.player_id → players` | RESTRICT | Prevent deleting a player who is referenced by team selections. |
| `player_performance.match_id → matches` | CASCADE | Performance belongs to the match. |
| `player_performance.player_id → players` | RESTRICT | Protect historical performance data from accidental deletion. |
| `points.team_id → fantasy_teams` | CASCADE | Points belong to the team. |
| `points.match_id → matches` | CASCADE | Points are per match. |
| `predictions.player_id → players` | CASCADE | Predictions are regenerable AI output for a player. |
| `predictions.match_id → matches` | CASCADE | Predictions are per match. |

## 6. Indexes

Created in `02_indexes.sql`: `players(role)`, `players(country)`,
`matches(match_date)`, `matches(status)`, `fantasy_teams(user_id)`,
`fantasy_teams(match_id)`, `fantasy_team_players(team_id)`,
`fantasy_team_players(player_id)`, `player_performance(player_id)`,
`player_performance(match_id)`, `points(team_id)`, `points(match_id)`,
`predictions(player_id)`, `predictions(match_id)`.

Unique constraints already index `users(email)`,
`fantasy_team_players(team_id, player_id)`,
`player_performance(match_id, player_id)` and `points(team_id, match_id)`.

## 7. Business rules are NOT in the database

The following rules are enforced by the **Service Layer**, not by the schema
(the schema only protects data integrity):

- Exactly 11 players per completed fantasy team
- Budget limit (`sum(player.price) <= FANTASY_BUDGET`, configured in `config.py`)
- Role distribution limits
- Exactly one captain and one vice-captain, and they must differ
- A user may only manage their own teams

## 8. Seed data

Generated deterministically (`random.seed(42)`) by
`backend/database/generate_seed.py` — clearly synthetic, no live cricket data.

- **Users**: 2 — `user@example.com / user123` (USER),
  `admin@example.com / admin123` (ADMIN). Passwords are bcrypt-hashed.
- **Players**: 40 across all four roles, prices 6.5–10.0.
- **Matches**: 8 — 5 `COMPLETED`, 3 `UPCOMING`.
- **Player performance**: 200 rows (each player has 5 historical records,
  enough for the ML model in Phase 8).

### Fantasy point formula (project-defined, configurable)

```text
fantasy_points = runs * POINTS_PER_RUN        (1)
               + sixes * POINTS_PER_SIX       (2)
               + wickets * POINTS_PER_WICKET  (20)
               + catches * POINTS_PER_CATCH   (10)
```

Values live in `backend/config.py`. `POINTS_PER_FOUR` is defined but unused,
because the original dataset has no "fours" field — no database field is
invented for it.

## 9. AI predictions table

`predictions` is **new** and exists solely for the AI/ML enhancement (player
performance prediction, risk analysis and team recommendation). It was not
part of the original Fantasy Cricket League System. It stores the model output
(predicted points, confidence, risk level, model version) so recommendations
can be explained and audited.

## 10. Open item — match eligibility

The original requirement says a fantasy team may only select players
"belonging to" the chosen match. The Phase 2 table list (8 tables, no squad
table) provides no explicit match↔player mapping. Options for Phase 6/10:

1. Treat all players as eligible for any match (simplest), or
2. Add a small `match_squads(match_id, player_id)` table later.

This will be resolved in the fantasy-team phase; it is noted here so the
decision is explicit rather than silent.
