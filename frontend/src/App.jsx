/**
 * Route configuration.
 *
 * Public routes:  /login, /register
 * Protected routes (wrapped in <AppLayout/>, which redirects to /login when
 * the user is not authenticated): dashboard, matches, team building, AI
 * recommendation, saved teams and the leaderboard.
 */
import { Route, Routes } from 'react-router-dom'

import AppLayout from './components/AppLayout'
import Dashboard from './pages/Dashboard'
import Leaderboard from './pages/Leaderboard'
import Login from './pages/Login'
import MatchDetail from './pages/MatchDetail'
import MatchList from './pages/MatchList'
import MyTeams from './pages/MyTeams'
import NotFound from './pages/NotFound'
import AiRecommendation from './pages/AiRecommendation'
import Register from './pages/Register'
import TeamBuilder from './pages/TeamBuilder'
import TeamDetail from './pages/TeamDetail'

function App() {
  return (
    <Routes>
      {/* Public */}
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />

      {/* Protected */}
      <Route element={<AppLayout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/matches" element={<MatchList />} />
        <Route path="/matches/:matchId" element={<MatchDetail />} />
        <Route path="/matches/:matchId/build" element={<TeamBuilder />} />
        <Route path="/matches/:matchId/recommend" element={<AiRecommendation />} />
        <Route path="/teams" element={<MyTeams />} />
        <Route path="/teams/:teamId" element={<TeamDetail />} />
        <Route path="/leaderboard" element={<Leaderboard />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  )
}

export default App
