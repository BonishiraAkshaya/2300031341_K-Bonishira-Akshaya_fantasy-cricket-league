/**
 * Fallback page for unknown routes (rendered inside the authenticated layout).
 */
import { Link } from 'react-router-dom'

export default function NotFound() {
  return (
    <div className="page">
      <div className="state-box state-box--empty">
        <h2>Page not found</h2>
        <p>The page you were looking for does not exist.</p>
        <Link to="/" className="btn btn--primary">Back to dashboard</Link>
      </div>
    </div>
  )
}
