# AI-Powered Fantasy Cricket League System

**AI-Powered Fantasy Cricket Decision Support & Team Optimization Platform**

## Problem Statement

Fantasy cricket requires users to build a team of real players under a budget
and role constraints, then score points based on how those players perform.
The original academic project automated this with a CLI. Deciding *which*
players to pick still relies on manual judgement and is hard to do well.

## Original System

The original **Fantasy Cricket League System** allowed users to:

- Register and log in
- Create fantasy cricket teams and select real players from upcoming matches
- Follow budget and role restrictions
- Track player performance and automatically calculate fantasy points
- View team performance, points and ranks
- Manage fantasy teams and store player, match, performance and team data

It also included Admin functionality: add players, add matches, and update
player statistics.

That system is the **foundation** of this project and is preserved.

## Enhanced System

This project keeps the original functionality and adds:

- **Web upgrade** – CLI replaced by a React single-page application.
- **Backend upgrade** – FastAPI REST API following Service Layer + DAO.
- **Database** – Supabase PostgreSQL.
- **AI/ML decision support** – player performance prediction, player risk
  analysis, AI team recommendation and AI team analysis, with explainable
  outputs.

> The AI features are enhancements. They did **not** exist in the original
> project.

## Objectives

1. Preserve and modernise the original Fantasy Cricket League System.
2. Provide a clean layered architecture (React → FastAPI → Service → DAO → Supabase).
3. Enforce team rules (11 players, budget, role limits, captain/vice-captain) on the backend.
4. Add explainable AI features to support team decisions.

## Features

- Authentication with hashed passwords and USER/ADMIN roles
- Players module (search, filter, sort)
- Matches module
- Fantasy team creation with full backend validation
- Captain / vice-captain selection with multipliers
- Fantasy point calculation and leaderboard
- Match history
- Admin dashboard
- AI: player prediction, risk analysis, team recommendation, team analysis

## Architecture

```text
React (Vite)
   |
REST API (Axios)
   |
FastAPI
   |
Service Layer
   |
DAO / Repository
   |
Supabase PostgreSQL
```

The AI layer lives inside the backend and reads data from the application
database.

## Technology Stack

| Layer     | Technology                                   |
|-----------|----------------------------------------------|
| Frontend  | React, Vite, React Router, Axios, CSS        |
| Backend   | Python, FastAPI, Pydantic, Uvicorn           |
| Database  | Supabase PostgreSQL                          |
| AI/ML     | pandas, numpy, scikit-learn (Random Forest)  |
| Deploy    | Netlify (frontend), Railway (backend), Supabase (db) |

## Database Design

Tables: `users`, `players`, `matches`, `fantasy_teams`,
`fantasy_team_players`, `player_performance`, `points`, `predictions`.

See `docs/database.md` for details.

## API Documentation

Interactive docs are available at `/docs` (Swagger UI) and `/redoc`.
A full endpoint list is maintained in `docs/architecture.md`.

## AI/ML Methodology

Historical player performance is cleaned and turned into features
(average runs/wickets/catches/sixes, recent form, consistency, price, role).
A `RandomForestRegressor` predicts future fantasy points. Risk is derived
from performance variation. Players are then scored with a weighted AI score
and optimised into a valid 11-player team under budget and role constraints.

## Machine Learning Pipeline

```text
Historical Data -> Data Cleaning -> Feature Engineering -> Train/Test Split
-> Preprocessing -> Model Training -> Evaluation (MAE / RMSE / R^2)
-> Prediction -> Prediction Storage
```

## Team Recommendation Logic

```text
AI Score = 40% Predicted Points + 25% Recent Form
         + 20% Consistency + 15% Value
```

Subject to: exactly 11 players, budget limit, role constraints, eligible
players only, no duplicates.

## Installation

```bash
# Backend
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt

# Frontend
cd ../frontend
npm install
```

## Environment Variables

Backend (`backend/.env`, copy from `backend/.env.example`):

```text
SUPABASE_URL=
SUPABASE_KEY=
SECRET_KEY=
```

Frontend (`frontend/.env`, copy from `frontend/.env.example`):

```text
VITE_API_URL=http://localhost:8000
```

Never commit `.env`.

## Running Locally

```bash
# Backend (from backend/)
venv\Scripts\python -m uvicorn main:app --reload --port 8000

# Frontend (from frontend/)
npm run dev
```

Backend: http://localhost:8000  ·  Swagger: http://localhost:8000/docs
Frontend: http://localhost:5173

## Testing

See the phase checklist in the project prompt. Manual API testing is done via
Swagger UI; team validation, scoring, leaderboard and AI endpoints are tested
phase by phase.

## Deployment

- Frontend → Netlify
- Backend → Railway
- Database → Supabase

## Future Enhancements

- Live cricket data integration
- AI assistant chat
- Advanced analytics and charts

## Screenshots

_To be added after the frontend is built._

## Project Status

Built phase by phase. Current phase: **Phase 1 — Project Setup**.
