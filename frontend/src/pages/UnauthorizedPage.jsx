import { Link } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { getDashboardPath } from '../utils/authStorage'

export function UnauthorizedPage() {
  const { user, isAuthenticated } = useAuth()

  return (
    <div className="status-page">
      <div className="panel-card status-card">
        <span className="eyebrow">403 &bull; Access Restricted</span>
        <h1>You do not have access to this workspace.</h1>
        <p>
          This route is reserved for a different role. Use your assigned
          dashboard instead.
        </p>
        <div className="hero-actions">
          {isAuthenticated && user ? (
            <Link to={getDashboardPath(user)} className="btn btn-primary">
              Go to My Dashboard
            </Link>
          ) : (
            <Link to="/login" className="btn btn-primary">
              Sign In
            </Link>
          )}
          <Link to="/" className="btn btn-outline">
            Home
          </Link>
        </div>
      </div>
    </div>
  )
}

