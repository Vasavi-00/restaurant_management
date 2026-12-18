import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { getDashboardPath } from '../utils/authStorage'

export function PublicOnlyRoute() {
  const { isAuthenticated, isLoading, user } = useAuth()

  if (isLoading) {
    return (
      <div className="page-loader" role="status" aria-live="polite">
        <div className="spinner" />
        <p>Loading...</p>
      </div>
    )
  }

  if (isAuthenticated && user) {
    return <Navigate to={getDashboardPath(user)} replace />
  }

  return <Outlet />
}

