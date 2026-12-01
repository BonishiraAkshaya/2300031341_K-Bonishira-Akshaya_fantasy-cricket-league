-- =============================================================================
-- AI-Powered Fantasy Cricket League System
-- 02_indexes.sql  --  Indexes for common lookups and joins
-- =============================================================================
--
-- Unique constraints in 01_schema.sql already create indexes for:
--   users(email), fantasy_team_players(team_id, player_id),
--   player_performance(match_id, player_id), points(team_id, match_id)
--
-- The indexes below cover the frequent single-column filters and joins used by
-- the API (player search/filter, match listing, team lookups, AI predictions).
-- Only indexes that are actually useful are created.
-- =============================================================================

-- Players: filter by role (team-building and ML feature grouping).
create index if not exists idx_players_role     on players (role);
create index if not exists idx_players_country  on players (country);

-- Matches: list upcoming matches and filter by status / date.
create index if not exists idx_matches_match_date on matches (match_date);
create index if not exists idx_matches_status     on matches (status);

-- Fantasy teams: "my teams" and "teams for a match".
create index if not exists idx_fantasy_teams_user_id  on fantasy_teams (user_id);
create index if not exists idx_fantasy_teams_match_id on fantasy_teams (match_id);

-- Fantasy team players: roster lookups by team or by player.
create index if not exists idx_ftp_team_id   on fantasy_team_players (team_id);
create index if not exists idx_ftp_player_id on fantasy_team_players (player_id);

-- Player performance: history per player, and per match.
create index if not exists idx_perf_player_id on player_performance (player_id);
create index if not exists idx_perf_match_id  on player_performance (match_id);

-- Points: leaderboard (by match) and per-team points.
create index if not exists idx_points_team_id  on points (team_id);
create index if not exists idx_points_match_id on points (match_id);

-- Predictions: per-player and per-match AI lookups.
create index if not exists idx_predictions_player_id on predictions (player_id);
create index if not exists idx_predictions_match_id  on predictions (match_id);
