import { useCallback, useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import { orderService } from '../services/orderService'
import { extractApiErrors } from '../utils/authStorage'

const TIMELINE_STEPS = [
  { key: 'PENDING', label: 'Order Placed' },
  { key: 'CONFIRMED', label: 'Restaurant Accepted' },
  { key: 'PREPARING', label: 'Preparing Food' },
  { key: 'READY_FOR_PICKUP', label: 'Ready for Pickup' },
  { key: 'DELIVERY_ASSIGNED', label: 'Delivery Partner Assigned' },
  { key: 'PICKED_UP', label: 'Order Picked Up' },
  { key: 'OUT_FOR_DELIVERY', label: 'Out for Delivery' },
  { key: 'DELIVERED', label: 'Delivered' },
]

const TERMINAL_STATUSES = ['DELIVERED', 'CANCELLED', 'REJECTED', 'FAILED']

export function OrderTrackingPage() {
  const { orderNumber } = useParams()
  const location = useLocation()
  const justPlaced = Boolean(location.state?.justPlaced)

  const [order, setOrder] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [errorMsg, setErrorMsg] = useState('')

  const [cancelReason, setCancelReason] = useState('')
  const [isCancelling, setIsCancelling] = useState(false)

  const [rating, setRating] = useState(5)
  const [reviewComment, setReviewComment] = useState('')
  const [isSubmittingReview, setIsSubmittingReview] = useState(false)
  const [actionMsg, setActionMsg] = useState({ type: '', text: '' })

  const loadOrder = useCallback(async () => {
    try {
      const data = await orderService.getMyOrder(orderNumber)
      setOrder(data)
      setErrorMsg('')
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not load order tracking.')
      setErrorMsg(parsed.message)
    } finally {
      setIsLoading(false)
    }
  }, [orderNumber])

  useEffect(() => {
    loadOrder()
  }, [loadOrder])

  // Real-time polling while order is active
  useEffect(() => {
    if (!order || TERMINAL_STATUSES.includes(order.status)) return undefined
    const interval = setInterval(loadOrder, 10000)
    return () => clearInterval(interval)
  }, [order, loadOrder])

  async function handleCancelOrder(event) {
    event.preventDefault()
    if (cancelReason.trim().length < 3) {
      setActionMsg({ type: 'error', text: 'Please enter a short cancellation reason.' })
      return
    }
    setIsCancelling(true)
    setActionMsg({ type: '', text: '' })
    try {
      const updated = await orderService.cancelOrder(orderNumber, cancelReason.trim())
      setOrder(updated)
      setActionMsg({
        type: 'success',
        text: 'Your order has been cancelled.',
      })
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not cancel order.')
      setActionMsg({ type: 'error', text: parsed.message })
    } finally {
      setIsCancelling(false)
    }
  }

  async function handleSubmitReview(event) {
    event.preventDefault()
    setIsSubmittingReview(true)
    setActionMsg({ type: '', text: '' })
    try {
      await orderService.submitReview({
        order_number: order.order_number,
        rating,
        comment: reviewComment.trim(),
      })
      setOrder((prev) => ({ ...prev, has_review: true }))
      setActionMsg({
        type: 'success',
        text: 'Thank you! Your rating and review have been published.',
      })
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not submit review.')
      setActionMsg({ type: 'error', text: parsed.message })
    } finally {
      setIsSubmittingReview(false)
    }
  }

  if (isLoading) {
    return (
      <div className="page-loader">
        <div className="spinner" />
        <p>Loading live order status...</p>
      </div>
    )
  }

  if (errorMsg || !order) {
    return (
      <div className="status-page">
        <div className="panel-card status-card">
          <h1>Order not found</h1>
          <p>{errorMsg}</p>
          <Link to="/orders" className="btn btn-primary">
            Go to My Orders
          </Link>
        </div>
      </div>
    )
  }

  const isNegativeTerminal = ['CANCELLED', 'REJECTED', 'FAILED'].includes(order.status)
  const activeStepIndex = TIMELINE_STEPS.findIndex((s) => s.key === order.status)

  return (
    <div className="dashboard-page">
      <div className="breadcrumb-row">
        <Link to="/orders">&larr; Back to My Orders</Link>
      </div>

      {justPlaced && (
        <div className="alert alert-success" role="status">
          Order <strong>{order.order_number}</strong> placed! Estimated delivery in{' '}
          {order.estimated_delivery_minutes} mins.
        </div>
      )}

      {actionMsg.text && (
        <div
          className={`alert ${actionMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
          role="alert"
        >
          {actionMsg.text}
        </div>
      )}

      <div className="page-header">
        <div>
          <span className="eyebrow">Live Order Tracking</span>
          <h1>Order {order.order_number}</h1>
          <p>
            From <strong>{order.restaurant_name}</strong> ({order.restaurant_area},{' '}
            {order.restaurant_city}) &bull; Placed{' '}
            {new Date(order.created_at).toLocaleString()}
          </p>
        </div>

        <div className="hero-actions">
          <button type="button" className="btn btn-outline btn-sm" onClick={loadOrder}>
            Refresh Status
          </button>
        </div>
      </div>

      <section className="panel-card">
        <div className="panel-title-row">
          <div>
            <h2>Order Progress</h2>
            <p className="panel-subtitle">
              Genuine status synced with PostgreSQL (auto-refreshes every 10s while active).
            </p>
          </div>
          <span
            className={`status-pill ${isNegativeTerminal ? 'inactive' : 'active'}`}
          >
            {order.status.replaceAll('_', ' ')}
          </span>
        </div>

        {isNegativeTerminal ? (
          <div className="alert alert-error" style={{ marginTop: '0.75rem' }}>
            <strong>Order {order.status.replaceAll('_', ' ')}:</strong>{' '}
            {order.cancellation_reason ||
              order.rejection_reason ||
              'Order could not be completed.'}
          </div>
        ) : (
          <div className="tracking-timeline">
            {TIMELINE_STEPS.map((step, index) => {
              const isCompleted = activeStepIndex >= index
              const isCurrent = activeStepIndex === index
              return (
                <div
                  key={step.key}
                  className={`timeline-step ${isCompleted ? 'completed' : ''} ${isCurrent ? 'current' : ''}`}
                >
                  <div className="timeline-dot">{isCompleted ? '✓' : index + 1}</div>
                  <span>{step.label}</span>
                </div>
              )
            })}
          </div>
        )}

        {order.status_history?.length > 0 && (
          <div className="history-log-list">
            <h3>Status History</h3>
            {order.status_history.map((entry) => (
              <div key={entry.id} className="history-log-row">
                <strong>{entry.status.replaceAll('_', ' ')}</strong>
                <span>{entry.note}</span>
                <small>{new Date(entry.created_at).toLocaleString()}</small>
              </div>
            ))}
          </div>
        )}
      </section>

      <div className="two-column-grid">
        <section className="panel-card">
          <h2>Ordered Items &amp; Bill</h2>
          <div className="checkout-items-mini">
            {order.items.map((item) => (
              <div key={item.id} className="checkout-mini-row">
                <span>
                  {item.quantity}&times; {item.product_name_snapshot} (&#8377;
                  {item.unit_price_snapshot})
                </span>
                <strong>&#8377;{item.item_subtotal}</strong>
              </div>
            ))}
          </div>

          <dl className="summary-list">
            <div>
              <dt>Subtotal</dt>
              <dd>&#8377;{order.subtotal}</dd>
            </div>
            {Number(order.discount_amount) > 0 && (
              <div>
                <dt>Discount ({order.coupon_code})</dt>
                <dd className="text-success">&minus;&#8377;{order.discount_amount}</dd>
              </div>
            )}
            <div>
              <dt>Delivery &amp; Platform Fee</dt>
              <dd>
                &#8377;
                {(Number(order.delivery_fee) + Number(order.platform_fee)).toFixed(2)}
              </dd>
            </div>
            <div>
              <dt>Taxes</dt>
              <dd>&#8377;{order.tax_amount}</dd>
            </div>
            <div className="bill-total-row">
              <dt>Total ({order.payment_method} &bull; {order.payment_status})</dt>
              <dd>&#8377;{order.final_total}</dd>
            </div>
          </dl>
        </section>

        <section className="panel-card">
          <h2>Delivery &amp; Partner Info</h2>
          <dl className="summary-list">
            <div>
              <dt>Recipient</dt>
              <dd>
                {order.delivery_address_snapshot?.full_name} (
                {order.delivery_address_snapshot?.phone})
              </dd>
            </div>
            <div>
              <dt>Delivery Address</dt>
              <dd>{order.delivery_address_snapshot?.formatted_address}</dd>
            </div>
            {order.delivery_instructions && (
              <div>
                <dt>Instructions</dt>
                <dd>{order.delivery_instructions}</dd>
              </div>
            )}
            <div>
              <dt>Delivery Partner</dt>
              <dd>
                {order.delivery_partner_info
                  ? `${order.delivery_partner_info.name} (${order.delivery_partner_info.phone || 'Contact via support'})`
                  : 'Will appear once assigned'}
              </dd>
            </div>
            {order.delivery_otp &&
              ['DELIVERY_ASSIGNED', 'PICKED_UP', 'OUT_FOR_DELIVERY'].includes(
                order.status,
              ) && (
                <div>
                  <dt>Delivery OTP (Share on arrival)</dt>
                  <dd>
                    <strong className="role-badge">{order.delivery_otp}</strong>
                  </dd>
                </div>
              )}
            {order.delivery_live_location && (
              <div>
                <dt>Partner Shared GPS</dt>
                <dd>
                  <a
                    href={`https://www.google.com/maps/search/?api=1&query=${order.delivery_live_location.latitude},${order.delivery_live_location.longitude}`}
                    target="_blank"
                    rel="noreferrer"
                  >
                    View Coordinates ({order.delivery_live_location.latitude},{' '}
                    {order.delivery_live_location.longitude}) &rarr;
                  </a>
                </dd>
              </div>
            )}
          </dl>

          {order.can_cancel && (
            <form className="auth-form" onSubmit={handleCancelOrder} style={{ marginTop: '1.25rem' }}>
              <h3>Cancel Order</h3>
              <input
                type="text"
                value={cancelReason}
                onChange={(e) => setCancelReason(e.target.value)}
                placeholder="Reason for cancellation..."
                required
              />
              <button
                type="submit"
                className="btn btn-outline btn-sm"
                disabled={isCancelling}
              >
                {isCancelling ? 'Cancelling...' : 'Cancel Eligible Order'}
              </button>
            </form>
          )}

          {order.status === 'DELIVERED' && !order.has_review && (
            <form className="auth-form" onSubmit={handleSubmitReview} style={{ marginTop: '1.25rem' }}>
              <h3>Rate &amp; Review Your Meal</h3>
              <div className="form-field">
                <label htmlFor="order-rating">Rating (1 to 5 Stars)</label>
                <select
                  id="order-rating"
                  value={rating}
                  onChange={(e) => setRating(Number(e.target.value))}
                >
                  <option value={5}>5 Stars — Excellent</option>
                  <option value={4}>4 Stars — Great</option>
                  <option value={3}>3 Stars — Good</option>
                  <option value={2}>2 Stars — Fair</option>
                  <option value={1}>1 Star — Needs Improvement</option>
                </select>
              </div>
              <textarea
                rows="2"
                value={reviewComment}
                onChange={(e) => setReviewComment(e.target.value)}
                placeholder="Share your experience with food quality & delivery..."
              />
              <button
                type="submit"
                className="btn btn-primary btn-sm"
                disabled={isSubmittingReview}
              >
                {isSubmittingReview ? 'Submitting...' : 'Submit Review'}
              </button>
            </form>
          )}

          {order.has_review && (
            <p className="table-subtext" style={{ marginTop: '1rem' }}>
              &#9733; You have already submitted a review for this order.
            </p>
          )}
        </section>
      </div>
    </div>
  )
}
