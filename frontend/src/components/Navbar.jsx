/**
 * Top navigation bar shown on every authenticated page.
 *
 * Uses NavLink so the active section is highlighted. "Logout" clears the JWT
 * and returns the user to the login screen.
 */
import { NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'
import { Avatar, Icon } from './ui'

const links = [
  { to: '/', label: 'Dashboard', icon: 'home', end: true },
  { to: '/matches', label: 'Matches', icon: 'calendar' },
  { to: '/teams', label: 'My Teams', icon: 'users' },
  { to: '/leaderboard', label: 'Leaderboard', icon: 'trophy' },
]

export default function Navbar() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/login', { replace: true })
  }

  return (
    <header className="navbar">
      <div className="navbar__inner">
        <NavLink to="/" className="navbar__brand" end>
          <span className="navbar__logo" aria-hidden="true">🏏</span>
          <span className="navbar__brand-text">
            <span>Fantasy Cricket AI</span>
            <span className="navbar__brand-sub">AI Analytics</span>
          </span>
        </NavLink>

        <nav className="navbar__links">
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={link.end}
              className={({ isActive }) =>
                `navbar__link${isActive ? ' navbar__link--active' : ''}`
              }
            >
              <Icon name={link.icon} size={16} />
              {link.label}
            </NavLink>
          ))}
        </nav>

        <div className="navbar__user">
          <Avatar name={user?.name} size="sm" title={user?.email} />
          <span className="navbar__user-meta">
            <span className="navbar__username" title={user?.email}>
              {user?.name || 'Player'}
            </span>
            <span className="navbar__role">
              {user?.user_type === 'ADMIN' ? 'Administrator' : 'Fantasy Manager'}
            </span>
          </span>
          <button
            type="button"
            className="btn btn--ghost btn--sm"
            onClick={handleLogout}
            title="Log out"
          >
            <Icon name="logout" size={16} />
            <span>Logout</span>
          </button>
        </div>
      </div>
    </header>
  )
}
