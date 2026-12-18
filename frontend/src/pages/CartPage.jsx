import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { DietaryDot } from '../components/ProductCard'
import { useCart } from '../hooks/useCart'
import { resolveMediaUrl } from '../services/api'
import { cartService } from '../services/cartService'
import { extractApiErrors } from '../utils/authStorage'

export function CartPage() {
  const {
    cart,
    isLoadingCart,
    updateItemQuantity,
    removeItem,
    applyCoupon,
    removeCoupon,
    clearCart,
  } = useCart()

  const [couponInput, setCouponInput] = useState('')
  const [availableCoupons, setAvailableCoupons] = useState([])
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })
  const [isUpdating, setIsUpdating] = useState(false)

  const restaurantId = cart?.restaurant_summary?.id || null

  useEffect(() => {
    cartService
      .listCoupons(restaurantId)
      .then(setAvailableCoupons)
      .catch(() => setAvailableCoupons([]))
  }, [restaurantId])

  async function handleQty(itemId, nextQty) {
    setIsUpdating(true)
    setStatusMsg({ type: '', text: '' })
    try {
      await updateItemQuantity(itemId, nextQty)
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not update quantity.')
      setStatusMsg({ type: 'error', text: parsed.message })
    } finally {
      setIsUpdating(false)
    }
  }

  async function handleApplyCoupon(codeToApply) {
    const code = (codeToApply || couponInput).trim().toUpperCase()
    if (!code) return
    setIsUpdating(true)
    setStatusMsg({ type: '', text: '' })
    try {
      await applyCoupon(code)
      setCouponInput('')
      setStatusMsg({ type: 'success', text: `Coupon ${code} applied!` })
    } catch (error) {
      const parsed = extractApiErrors(error, 'Coupon could not be applied.')
      setStatusMsg({ type: 'error', text: parsed.message })
    } finally {
      setIsUpdating(false)
    }
  }

  async function handleRemoveCoupon() {
    setIsUpdating(true)
    try {
      await removeCoupon()
      setStatusMsg({ type: '', text: '' })
    } finally {
      setIsUpdating(false)
    }
  }

  if (isLoadingCart) {
    return (
      <div className="page-loader">
        <div className="spinner" />
        <p>Loading your cart...</p>
      </div>
    )
  }

  const items = cart?.items || []
  const totals = cart?.totals || {}
  const rest = cart?.restaurant_summary

  if (items.length === 0) {
    return (
      <div className="status-page">
        <div className="panel-card status-card empty-cart-card">
          <div className="empty-cart-illustration" aria-hidden="true">
            <svg viewBox="0 0 80 80" width="68" height="68" fill="none">
              <circle cx="40" cy="40" r="36" fill="#FFF2E6" />
              <path
                d="M22 26H58L54 50H26L22 26Z"
                stroke="#FC8019"
                strokeWidth="3"
                strokeLinejoin="round"
              />
              <path
                d="M32 26V21C32 17.7 35.6 15 40 15C44.4 15 48 17.7 48 21V26"
                stroke="#FC8019"
                strokeWidth="3"
              />
            </svg>
          </div>
          <h1>Your cart is empty</h1>
          <p className="muted-text">
            Good food is always cooking! Explore approved local restaurants and add
            your favorite dishes to get started.
          </p>
          <div className="hero-actions">
            <Link to="/restaurants" className="btn btn-primary">
              Browse Restaurants
            </Link>
            <Link to="/menu" className="btn btn-outline">
              Explore Dishes
            </Link>
          </div>
        </div>
      </div>
    )
  }

  const minOrder = Number(rest?.minimum_order_amount || 0)
  const subtotalNum = Number(totals.subtotal || 0)
  const belowMinOrder = minOrder > 0 && subtotalNum < minOrder

  return (
    <div className="dashboard-page">
      <div className="page-header">
        <div>
          <span className="eyebrow">Shopping Cart</span>
          <h1>Your Order from {rest?.name}</h1>
          <p>
            {rest?.area}, {rest?.city} &bull; Est. delivery {rest?.estimated_delivery_minutes} mins
          </p>
        </div>

        <div className="hero-actions">
          <Link to={`/restaurants/${rest?.slug}`} className="btn btn-outline btn-sm">
            + Add More Items
          </Link>
          <button
            type="button"
            className="btn btn-outline btn-sm"
            disabled={isUpdating}
            onClick={clearCart}
          >
            Clear Cart
          </button>
        </div>
      </div>

      {statusMsg.text && (
        <div
          className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
          role="alert"
        >
          {statusMsg.text}
        </div>
      )}

      {totals.coupon_error && (
        <div className="alert alert-error" role="alert">
          {totals.coupon_error}
        </div>
      )}

      {belowMinOrder && (
        <div className="alert alert-error" role="alert">
          Minimum order amount for {rest?.name} is ₹{minOrder.toFixed(2)}. Add ₹
          {(minOrder - subtotalNum).toFixed(2)} more to proceed to checkout.
        </div>
      )}

      <div className="admin-grid">
        <section className="panel-card">
          <h2>Cart Items ({totals.total_items})</h2>
          <div className="cart-items-list">
            {items.map((item) => (
              <div key={item.id} className="cart-line-item">
                <div className="cart-item-left">
                  {item.product.image ? (
                    <img
                      src={resolveMediaUrl(item.product.image)}
                      alt={item.product.name}
                      className="menu-thumb-img"
                    />
                  ) : (
                    <div className="menu-thumb-fallback" aria-hidden="true">
                      {item.product.name.slice(0, 2).toUpperCase()}
                    </div>
                  )}
                  <div>
                    <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
                      <DietaryDot type={item.product.dietary_type} />
                      <strong>{item.product.name}</strong>
                    </div>
                    <p className="table-subtext">
                      &#8377;{item.unit_price} each
                    </p>
                  </div>
                </div>

                <div className="cart-item-right">
                  <div className="qty-stepper">
                    <button
                      type="button"
                      disabled={isUpdating}
                      onClick={() => handleQty(item.id, item.quantity - 1)}
                      aria-label="Decrease quantity"
                    >
                      &minus;
                    </button>
                    <span>{item.quantity}</span>
                    <button
                      type="button"
                      disabled={isUpdating}
                      onClick={() => handleQty(item.id, item.quantity + 1)}
                      aria-label="Increase quantity"
                    >
                      +
                    </button>
                  </div>
                  <strong className="cart-item-total">
                    &#8377;{item.item_subtotal}
                  </strong>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    disabled={isUpdating}
                    onClick={() => removeItem(item.id)}
                  >
                    Remove
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="panel-card">
          <h2>Apply Coupon &amp; Bill Summary</h2>

          {cart?.coupon_summary ? (
            <div className="applied-coupon-box">
              <div>
                <strong>{cart.coupon_summary.code}</strong>
                <p className="table-subtext">{cart.coupon_summary.title}</p>
              </div>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={handleRemoveCoupon}
                disabled={isUpdating}
              >
                Remove
              </button>
            </div>
          ) : (
            <div className="coupon-input-row">
              <input
                type="text"
                value={couponInput}
                onChange={(e) => setCouponInput(e.target.value)}
                placeholder="Enter coupon code (e.g. WELCOME50)"
                aria-label="Coupon code"
              />
              <button
                type="button"
                className="btn btn-outline"
                disabled={isUpdating || !couponInput.trim()}
                onClick={() => handleApplyCoupon()}
              >
                Apply
              </button>
            </div>
          )}

          {availableCoupons.length > 0 && !cart?.coupon_summary && (
            <div className="offers-mini-list">
              <span className="table-subtext">Available offers:</span>
              {availableCoupons.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  className="offer-chip-btn"
                  onClick={() => handleApplyCoupon(c.code)}
                >
                  <strong>{c.code}</strong> &bull; {c.title}
                </button>
              ))}
            </div>
          )}

          <dl className="summary-list" style={{ marginTop: '1.1rem' }}>
            <div>
              <dt>Item Subtotal</dt>
              <dd>&#8377;{totals.subtotal}</dd>
            </div>
            {Number(totals.discount_amount) > 0 && (
              <div>
                <dt>Coupon Discount</dt>
                <dd className="text-success">&minus;&#8377;{totals.discount_amount}</dd>
              </div>
            )}
            <div>
              <dt>Delivery Fee</dt>
              <dd>
                {Number(totals.delivery_fee) === 0 ? 'Free' : `₹${totals.delivery_fee}`}
              </dd>
            </div>
            <div>
              <dt>Platform Fee</dt>
              <dd>&#8377;{totals.platform_fee}</dd>
            </div>
            <div>
              <dt>Taxes (GST)</dt>
              <dd>&#8377;{totals.tax_amount}</dd>
            </div>
            <div className="bill-total-row">
              <dt>To Pay</dt>
              <dd>&#8377;{totals.final_total}</dd>
            </div>
          </dl>

          <Link
            to="/checkout"
            className={`btn btn-primary btn-block ${belowMinOrder ? 'disabled-link' : ''}`}
            style={{ marginTop: '1.25rem' }}
            onClick={(e) => {
              if (belowMinOrder) e.preventDefault()
            }}
          >
            Proceed to Checkout &bull; &#8377;{totals.final_total}
          </Link>
        </section>
      </div>
    </div>
  )
}
