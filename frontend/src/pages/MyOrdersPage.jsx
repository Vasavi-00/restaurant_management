import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { orderService } from '../services/orderService'
import { extractApiErrors } from '../utils/authStorage'

export function MyOrdersPage() {
  const [scope, setScope] = useState('')
  const [orders, setOrders] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [errorMsg, setErrorMsg] = useState('')

  const loadOrders = useCallback(async () => {
    setIsLoading(true)
    setErrorMsg('')
    try {
      const list = await orderService.listMyOrders(scope)
      setOrders(list)
    } catch (error) {
      const parsed = extractApiErrors(error, 'Failed to load orders.')
      setErrorMsg(parsed.message)
    } finally {
      setIsLoading(false)
    }
  }, [scope])

  useEffect(() => {
    loadOrders()
  }, [loadOrders])

  return (
    <div className="dashboard-page">
      <div className="page-header">
        <div>
          <span className="eyebrow">Customer Orders</span>
          <h1>My Orders</h1>
          <p>Track active deliveries and review your previous orders.</p>
        </div>

        <div className="tab-switcher" role="tablist" aria-label="Order filter">
          <button
            type="button"
            className={`tab-btn ${scope === '' ? 'active' : ''}`}
            onClick={() => setScope('')}
          >
            All Orders
          </button>
          <button
            type="button"
            className={`tab-btn ${scope === 'active' ? 'active' : ''}`}
            onClick={() => setScope('active')}
          >
            Current Orders
          </button>
          <button
            type="button"
            className={`tab-btn ${scope === 'history' ? 'active' : ''}`}
            onClick={() => setScope('history')}
          >
            Previous Orders
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="alert alert-error" role="alert">
          {errorMsg}
        </div>
      )}

      {isLoading ? (
        <div className="page-loader">
          <div className="spinner" />
          <p>Loading your orders...</p>
        </div>
      ) : orders.length === 0 ? (
        <div className="panel-card empty-state-card">
          <h3>No orders found</h3>
          <p className="muted-text">
            You haven&apos;t placed any orders in this category yet.
          </p>
          <Link to="/restaurants" className="btn btn-primary">
            Explore Restaurants
          </Link>
        </div>
      ) : (
        <div className="orders-list-stack">
          {orders.map((order) => {
            const isNegative = ['CANCELLED', 'REJECTED', 'FAILED'].includes(order.status)
            return (
              <article key={order.id} className="panel-card order-summary-card">
                <div className="panel-title-row">
                  <div>
                    <span className="table-subtext">Order #{order.order_number}</span>
                    <h3>{order.restaurant_name}</h3>
                    <p className="table-subtext">
                      {new Date(order.created_at).toLocaleString()} &bull;{' '}
                      {order.payment_method} ({order.payment_status})
                    </p>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <span className={`status-pill ${isNegative ? 'inactive' : 'active'}`}>
                      {order.status.replaceAll('_', ' ')}
                    </span>
                    <div style={{ marginTop: '0.35rem', fontSize: '1.1rem' }}>
                      <strong>&#8377;{order.final_total}</strong>
                    </div>
                  </div>
                </div>

                <p className="order-items-line">
                  {order.items
                    .map((i) => `${i.quantity}× ${i.product_name_snapshot}`)
                    .join(', ')}
                </p>

                <div className="hero-actions">
                  <Link
                    to={`/orders/${order.order_number}`}
                    className="btn btn-primary btn-sm"
                  >
                    {['DELIVERED', 'CANCELLED', 'REJECTED', 'FAILED'].includes(order.status)
                      ? 'View Details & Receipt'
                      : 'Track Live Order'}
                  </Link>
                  <Link
                    to={`/restaurants/${order.restaurant_slug}`}
                    className="btn btn-outline btn-sm"
                  >
                    View Restaurant
                  </Link>
                </div>
              </article>
            )
          })}
        </div>
      )}
    </div>
  )
}
