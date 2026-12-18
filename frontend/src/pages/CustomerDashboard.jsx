import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ProductCard } from '../components/ProductCard'
import { ProductDetailModal } from '../components/ProductDetailModal'
import { RestaurantCard } from '../components/RestaurantCard'
import { useAuth } from '../hooks/useAuth'
import { useCart } from '../hooks/useCart'
import { useLocationSelector } from '../hooks/useLocationSelector'
import { addressService } from '../services/addressService'
import { orderService } from '../services/orderService'

export function CustomerDashboard() {
  const { user } = useAuth()
  const { totalItems, refreshNotificationsCount } = useCart()
  const {
    savedAddresses,
    selectedLocation,
    openLocationModal,
    selectSavedAddress,
    refreshAddresses,
    clearLocation,
  } = useLocationSelector()

  const displayName = user?.first_name || user?.username
  const [activeTab, setActiveTab] = useState('overview')
  const [orders, setOrders] = useState([])
  const [payments, setPayments] = useState([])
  const [notifications, setNotifications] = useState([])
  const [favRestaurants, setFavRestaurants] = useState([])
  const [favProducts, setFavProducts] = useState([])
  const [selectedProduct, setSelectedProduct] = useState(null)

  const loadCustomerHub = useCallback(async () => {
    try {
      const [ordList, payList, notifList, favRestList, favProdList] = await Promise.all([
        orderService.listMyOrders(),
        orderService.listPaymentHistory(),
        orderService.listNotifications(),
        orderService.listFavoriteRestaurants(),
        orderService.listFavoriteProducts(),
      ])
      setOrders(ordList)
      setPayments(payList)
      setNotifications(notifList)
      setFavRestaurants(favRestList)
      setFavProducts(favProdList)
    } catch {
      // Errors handled gracefully
    }
  }, [])

  useEffect(() => {
    loadCustomerHub()
  }, [loadCustomerHub])

  async function handleSetDefault(id) {
    const updated = await addressService.setDefaultAddress(id)
    await refreshAddresses()
    selectSavedAddress(updated)
  }

  async function handleDelete(id) {
    await addressService.deleteAddress(id)
    await refreshAddresses()
    if (selectedLocation?.addressId === id) {
      clearLocation()
    }
  }

  async function handleMarkRead(id) {
    await orderService.markNotificationRead(id)
    setNotifications((prev) =>
      prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)),
    )
    refreshNotificationsCount()
  }

  async function handleMarkAllRead() {
    await orderService.markAllNotificationsRead()
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })))
    refreshNotificationsCount()
  }

  const unreadCount = notifications.filter((n) => !n.is_read).length

  return (
    <div className="dashboard-page">
      <div className="page-header">
        <div>
          <span className="role-badge" data-role="CUSTOMER">Customer Portal</span>
          <h1>Welcome back, {displayName}</h1>
          <p>
            Manage your addresses, track orders, view payment history, and browse favorites.
          </p>
        </div>

        <div className="hero-actions">
          <Link to="/restaurants" className="btn btn-primary btn-sm">
            Browse Restaurants
          </Link>
          <Link to="/cart" className="btn btn-outline btn-sm">
            Cart ({totalItems})
          </Link>
          <Link to="/profile" className="btn btn-outline btn-sm">
            Edit Profile
          </Link>
        </div>
      </div>

      <div className="tab-switcher" role="tablist" aria-label="Customer sections">
        <button
          type="button"
          className={`tab-btn ${activeTab === 'overview' ? 'active' : ''}`}
          onClick={() => setActiveTab('overview')}
        >
          Overview &amp; Addresses
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'orders' ? 'active' : ''}`}
          onClick={() => setActiveTab('orders')}
        >
          My Orders ({orders.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'favorites' ? 'active' : ''}`}
          onClick={() => setActiveTab('favorites')}
        >
          Favorites ({favRestaurants.length + favProducts.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'payments' ? 'active' : ''}`}
          onClick={() => setActiveTab('payments')}
        >
          Payments ({payments.length})
        </button>
        <button
          type="button"
          className={`tab-btn ${activeTab === 'notifications' ? 'active' : ''}`}
          onClick={() => setActiveTab('notifications')}
        >
          Notifications {unreadCount > 0 ? `(${unreadCount})` : ''}
        </button>
      </div>

      {activeTab === 'overview' && (
        <div className="dashboard-grid">
          <article className="panel-card">
            <h3>Account Summary</h3>
            <dl className="summary-list">
              <div>
                <dt>Name</dt>
                <dd>
                  {[user?.first_name, user?.last_name].filter(Boolean).join(' ') ||
                    user?.username}
                </dd>
              </div>
              <div>
                <dt>Email</dt>
                <dd>{user?.email || 'Not set'}</dd>
              </div>
              <div>
                <dt>Phone</dt>
                <dd>{user?.phone || 'Not set'}</dd>
              </div>
              <div>
                <dt>Active Location</dt>
                <dd>{selectedLocation?.formatted || 'Not selected'}</dd>
              </div>
            </dl>
            <div className="hero-actions" style={{ marginTop: '1rem' }}>
              <Link to="/orders" className="btn btn-outline btn-sm">
                View All Orders
              </Link>
              <Link to="/help" className="btn btn-outline btn-sm">
                Help &amp; Support
              </Link>
            </div>
          </article>

          <article className="panel-card">
            <div className="panel-title-row">
              <div>
                <h3>Saved Delivery Addresses ({savedAddresses.length})</h3>
                <p className="panel-subtitle">
                  Saved in PostgreSQL for location filtering and checkout.
                </p>
              </div>
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={openLocationModal}
              >
                Manage Addresses
              </button>
            </div>

            {savedAddresses.length === 0 ? (
              <p className="muted-text">
                No saved addresses yet. Click &ldquo;Manage Addresses&rdquo; to add one.
              </p>
            ) : (
              <div className="saved-address-list">
                {savedAddresses.map((addr) => (
                  <div
                    key={addr.id}
                    className={`saved-address-card ${selectedLocation?.addressId === addr.id ? 'selected' : ''}`}
                  >
                    <div className="saved-address-top">
                      <span className="role-badge">{addr.label}</span>
                      {addr.is_default && (
                        <span className="status-pill active">Default</span>
                      )}
                    </div>
                    <p className="saved-address-name">
                      {addr.full_name} &bull; {addr.phone}
                    </p>
                    <p className="saved-address-text">{addr.formatted_address}</p>
                    <div className="saved-address-actions">
                      <button
                        type="button"
                        className="btn btn-outline btn-sm"
                        onClick={() => selectSavedAddress(addr)}
                      >
                        Use Location
                      </button>
                      {!addr.is_default && (
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          onClick={() => handleSetDefault(addr.id)}
                        >
                          Set Default
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn btn-outline btn-sm"
                        onClick={() => handleDelete(addr.id)}
                      >
                        Delete
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </article>
        </div>
      )}

      {activeTab === 'orders' && (
        <section className="panel-card">
          <div className="panel-title-row">
            <div>
              <h2>Recent Orders</h2>
              <p className="panel-subtitle">Click any order to track progress or rate.</p>
            </div>
            <Link to="/orders" className="btn btn-outline btn-sm">
              Full Orders Page
            </Link>
          </div>

          {orders.length === 0 ? (
            <p className="muted-text">No orders placed yet.</p>
          ) : (
            <div className="saved-address-list">
              {orders.map((o) => (
                <div key={o.id} className="saved-address-card">
                  <div className="panel-title-row">
                    <div>
                      <strong>
                        {o.order_number} &bull; {o.restaurant_name}
                      </strong>
                      <p className="table-subtext">
                        {new Date(o.created_at).toLocaleString()} &bull; ₹{o.final_total}
                      </p>
                    </div>
                    <Link
                      to={`/orders/${o.order_number}`}
                      className="btn btn-primary btn-sm"
                    >
                      {o.status.replaceAll('_', ' ')} &rarr;
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      {activeTab === 'favorites' && (
        <div className="menu-workspace-stack">
          <section className="panel-card">
            <h2>Favorite Restaurants ({favRestaurants.length})</h2>
            {favRestaurants.length === 0 ? (
              <p className="muted-text">
                Tap the heart icon on a restaurant page to save it here.
              </p>
            ) : (
              <div className="restaurants-grid" style={{ marginTop: '0.85rem' }}>
                {favRestaurants.map((r) => (
                  <RestaurantCard key={r.id} restaurant={r} />
                ))}
              </div>
            )}
          </section>

          <section className="panel-card">
            <h2>Favorite Dishes ({favProducts.length})</h2>
            {favProducts.length === 0 ? (
              <p className="muted-text">
                Tap the heart icon on any dish card to save your go-to meals.
              </p>
            ) : (
              <div className="products-grid" style={{ marginTop: '0.85rem' }}>
                {favProducts.map((p) => (
                  <ProductCard
                    key={p.id}
                    product={p}
                    showRestaurant
                    isFavorited
                    onSelect={setSelectedProduct}
                    onToggleFavorite={async (pid) => {
                      await orderService.toggleFavoriteProduct(pid)
                      setFavProducts((prev) => prev.filter((item) => item.id !== pid))
                    }}
                  />
                ))}
              </div>
            )}
          </section>
        </div>
      )}

      {activeTab === 'payments' && (
        <section className="panel-card">
          <h2>Payment History</h2>
          {payments.length === 0 ? (
            <p className="muted-text">No payment records yet.</p>
          ) : (
            <div className="table-scroll">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>Order</th>
                    <th>Restaurant</th>
                    <th>Method</th>
                    <th>Amount</th>
                    <th>Status</th>
                    <th>Date</th>
                  </tr>
                </thead>
                <tbody>
                  {payments.map((tx) => (
                    <tr key={tx.id}>
                      <td>
                        <Link to={`/orders/${tx.order_number}`}>
                          <strong>{tx.order_number}</strong>
                        </Link>
                      </td>
                      <td>{tx.restaurant_name}</td>
                      <td>{tx.payment_method}</td>
                      <td>&#8377;{tx.amount}</td>
                      <td>
                        <span
                          className={`status-pill ${tx.status === 'PAID' ? 'active' : 'inactive'}`}
                        >
                          {tx.status}
                        </span>
                      </td>
                      <td>{new Date(tx.created_at).toLocaleString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {activeTab === 'notifications' && (
        <section className="panel-card">
          <div className="panel-title-row">
            <div>
              <h2>Notifications</h2>
              <p className="panel-subtitle">Order and account updates from Zestora.</p>
            </div>
            {unreadCount > 0 && (
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={handleMarkAllRead}
              >
                Mark All Read
              </button>
            )}
          </div>

          {notifications.length === 0 ? (
            <p className="muted-text">You have no notifications yet.</p>
          ) : (
            <div className="saved-address-list">
              {notifications.map((n) => (
                <div
                  key={n.id}
                  className={`saved-address-card ${!n.is_read ? 'selected' : ''}`}
                >
                  <div className="panel-title-row">
                    <div>
                      <strong>{n.title}</strong>
                      <p className="saved-address-text">{n.message}</p>
                      <small className="table-subtext">
                        {new Date(n.created_at).toLocaleString()}
                      </small>
                    </div>
                    <div className="hero-actions">
                      {n.order_number && (
                        <Link
                          to={`/orders/${n.order_number}`}
                          className="btn btn-outline btn-sm"
                        >
                          View Order
                        </Link>
                      )}
                      {!n.is_read && (
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          onClick={() => handleMarkRead(n.id)}
                        >
                          Mark Read
                        </button>
                      )}
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      )}

      <ProductDetailModal
        product={selectedProduct}
        onClose={() => setSelectedProduct(null)}
      />
    </div>
  )
}
