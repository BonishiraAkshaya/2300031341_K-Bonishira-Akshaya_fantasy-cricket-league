/**
 * Layout wrapper for authenticated pages.
 *
 * While the session is restoring it shows a spinner; if there is no user it
 * redirects to `/login` (remembering where the user was heading). Otherwise it
 * renders the navbar and the matched child route via <Outlet />.
 */
import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import Navbar from './Navbar'
import { Loading } from './ui'

export default function AppLayout() {
  const { isAuthenticated, loading } = useAuth()
  const location = useLocation()

  if (loading) {
    return (
      <div className="page-center">
        <Loading label="Checking your session..." />
      </div>
    )
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace state={{ from: location }} />
  }

  return (
    <div className="app-shell">
      <Navbar />
      <main className="app-main">
        <Outlet />
      </main>
      <footer className="app-footer">
        AI-Powered Fantasy Cricket League — predictions use historical/sample
        data and are not guaranteed match outcomes.
      </footer>
    </div>
  )
}
