import { Navigate, Outlet } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { ROLES } from '../utils/authStorage'

/**
 * Keeps the Customer Website (Home, Restaurants, Menu) separated from
 * Restaurant Partner and Delivery Partner operational dashboards.
 */
export function CustomerPortalRoute() {
  const { isAuthenticated, isLoading, role } = useAuth()

  if (isLoading) {
    return (
      <div className="page-loader" role="status" aria-live="polite">
        <div className="spinner" />
        <p>Loading...</p>
      </div>
    )
  }

  if (isAuthenticated && role === ROLES.RESTAURANT) {
    return <Navigate to="/partner" replace />
  }

  if (isAuthenticated && role === ROLES.DELIVERY) {
    return <Navigate to="/delivery" replace />
  }

  return <Outlet />
}
