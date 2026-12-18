import { Navigate, Outlet, useLocation } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { ROLES } from '../utils/authStorage'

export function ProtectedRoute({ allowedRoles }) {
  const { isAuthenticated, isLoading, role } = useAuth()
  const location = useLocation()

  if (isLoading) {
    return (
      <div className="page-loader" role="status" aria-live="polite">
        <div className="spinner" />
        <p>Verifying your session...</p>
      </div>
    )
  }

  if (!isAuthenticated) {
    const loginPath = allowedRoles?.includes(ROLES.ADMIN)
      ? '/admin/login'
      : allowedRoles?.includes(ROLES.DELIVERY)
        ? '/delivery/login'
        : '/login'
    return <Navigate to={loginPath} replace state={{ from: location }} />
  }

  if (allowedRoles && !allowedRoles.includes(role)) {
    return <Navigate to="/unauthorized" replace />
  }

  return <Outlet />
}

