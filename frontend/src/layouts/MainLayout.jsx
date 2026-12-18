import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom'
import { CartConflictModal } from '../components/CartConflictModal'
import { LocationModal } from '../components/LocationModal'
import { useAuth } from '../hooks/useAuth'
import { useCart } from '../hooks/useCart'
import { useLocationSelector } from '../hooks/useLocationSelector'
import { getDashboardPath, ROLE_LABELS, ROLES } from '../utils/authStorage'

export function MainLayout() {
  const { user, role, isAuthenticated, logout } = useAuth()
  const { selectedLocation, openLocationModal } = useLocationSelector()
  const { totalItems, unreadNotifications } = useCart()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/login', { replace: true })
  }

  const isCustomerOrGuest = !isAuthenticated || role === ROLES.CUSTOMER
  const dashboardPath = getDashboardPath(user)
  const brandDestination = isCustomerOrGuest ? '/' : dashboardPath

  const brandSubtitle =
    role === ROLES.RESTAURANT
      ? 'Restaurant Partner Portal'
      : role === ROLES.DELIVERY
        ? 'Delivery Partner Portal'
        : role === ROLES.ADMIN
          ? 'Platform Admin Portal'
          : 'Fresh Food Delivered'

  return (
    <div className="app-shell">
      <header className="top-nav">
        <div className="nav-inner">
          <div className="nav-brand-group">
            <Link to={brandDestination} className="brand-link">
              <span className="brand-mark" aria-hidden="true">
                <svg viewBox="0 0 32 32" width="22" height="22" fill="none">
                  <path
                    d="M16 3C11.5 8 9 11.8 9 16.5C9 20.6 12.1 24 16 24C19.9 24 23 20.6 23 16.5C23 11.8 20.5 8 16 3Z"
                    fill="currentColor"
                  />
                  <path
                    d="M16 11C14.2 13.4 13.2 15.1 13.2 17.2C13.2 19 14.5 20.4 16 20.4C17.5 20.4 18.8 19 18.8 17.2C18.8 15.1 17.8 13.4 16 11Z"
                    fill="#FF6B2C"
                  />
                </svg>
              </span>
              <span className="brand-text">
                <strong>Zestora</strong>
                <small>{brandSubtitle}</small>
              </span>
            </Link>

            {isCustomerOrGuest && (
              <button
                type="button"
                className="location-trigger-btn"
                onClick={openLocationModal}
                title="Change delivery location"
              >
                <span className="location-pin" aria-hidden="true">&#9679;</span>
                <span className="location-trigger-text">
                  <strong>
                    {selectedLocation?.label || 'Delivery Location'}
                  </strong>
                  <small>
                    {selectedLocation?.formatted || 'Select city or address'}
                  </small>
                </span>
                <span className="location-chevron" aria-hidden="true">&#9662;</span>
              </button>
            )}
          </div>

          <nav className="nav-links" aria-label="Main navigation">
            {isCustomerOrGuest && (
              <>
                <NavLink to="/" end>
                  Home
                </NavLink>
                <NavLink to="/restaurants">Restaurants</NavLink>
                <NavLink to="/menu">Menu</NavLink>
                <NavLink to="/help">Help</NavLink>
              </>
            )}

            {isAuthenticated ? (
              <>
                {role === ROLES.CUSTOMER && (
                  <>
                    <NavLink to="/orders">Orders</NavLink>
                    <NavLink to="/cart" className="cart-nav-pill">
                      Cart ({totalItems})
                    </NavLink>
                  </>
                )}
                <NavLink to={dashboardPath}>
                  {role === ROLES.RESTAURANT
                    ? 'Restaurant Dashboard'
                    : role === ROLES.ADMIN
                      ? 'Platform Admin'
                      : role === ROLES.DELIVERY
                        ? 'Delivery Portal'
                        : `Hub${unreadNotifications > 0 ? ` (${unreadNotifications})` : ''}`}
                </NavLink>
                {role === ROLES.ADMIN && (
                  <NavLink to="/restaurants">Storefront</NavLink>
                )}
                <NavLink to="/profile">Profile</NavLink>
                <div className="nav-user-meta">
                  <span className="role-badge" data-role={role}>
                    {ROLE_LABELS[role] || role}
                  </span>
                  <span className="nav-username">{user?.username}</span>
                </div>
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  onClick={handleLogout}
                >
                  Sign Out
                </button>
              </>
            ) : (
              <>
                <NavLink to="/login">Sign In</NavLink>
                <NavLink to="/admin/login">Admin Portal</NavLink>
                <Link to="/register" className="btn btn-primary btn-sm">
                  Create Account
                </Link>
              </>
            )}
          </nav>
        </div>
      </header>

      <main className="main-content">
        <Outlet />
      </main>

      {isCustomerOrGuest && <LocationModal />}
      {role === ROLES.CUSTOMER && <CartConflictModal />}

      <footer className="app-footer">
        <div className="footer-inner">
          <div>
            <strong>Zestora</strong>
            <p>
              Modern multi-restaurant ordering, kitchen management, and live delivery platform.
            </p>
          </div>
          <div className="footer-links">
            {isCustomerOrGuest && (
              <>
                <Link to="/restaurants">Restaurants</Link>
                <Link to="/menu">Menu</Link>
                <Link to="/help">Help &amp; Policies</Link>
              </>
            )}
            {!isAuthenticated && (
              <>
                <Link to="/login">Partner Sign In</Link>
                <Link to="/delivery/login">Delivery Sign In</Link>
                <Link to="/admin/login">Admin Portal</Link>
                <Link to="/register">Customer Sign Up</Link>
              </>
            )}
          </div>
        </div>
      </footer>
    </div>
  )
}
