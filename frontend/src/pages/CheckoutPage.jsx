import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useCart } from '../hooks/useCart'
import { useLocationSelector } from '../hooks/useLocationSelector'
import { orderService } from '../services/orderService'
import { extractApiErrors } from '../utils/authStorage'

export function CheckoutPage() {
  const navigate = useNavigate()
  const { cart, isLoadingCart, refreshCart, refreshNotificationsCount } = useCart()
  const { savedAddresses, selectedLocation, openLocationModal } = useLocationSelector()

  const [selectedAddressId, setSelectedAddressId] = useState('')
  const [deliveryInstructions, setDeliveryInstructions] = useState('')
  const [paymentMethod, setPaymentMethod] = useState('COD')
  const [paymentConfig, setPaymentConfig] = useState({
    cod_enabled: true,
    razorpay_enabled: false,
    razorpay_key_id: null,
  })
  const [confirmChecked, setConfirmChecked] = useState(false)
  const [errorMsg, setErrorMsg] = useState('')
  const [isPlacing, setIsPlacing] = useState(false)

  const idempotencyKey = useMemo(
    () => `zestora-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`,
    [],
  )

  useEffect(() => {
    orderService.getPaymentConfig().then(setPaymentConfig).catch(() => {})
  }, [])

  useEffect(() => {
    if (selectedAddressId || savedAddresses.length === 0) return
    const preferred =
      savedAddresses.find((a) => a.id === selectedLocation?.addressId) ||
      savedAddresses.find((a) => a.is_default) ||
      savedAddresses[0]
    if (preferred) {
      setSelectedAddressId(String(preferred.id))
    }
  }, [savedAddresses, selectedLocation, selectedAddressId])

  if (isLoadingCart) {
    return (
      <div className="page-loader">
        <div className="spinner" />
        <p>Preparing checkout...</p>
      </div>
    )
  }

  const items = cart?.items || []
  const totals = cart?.totals || {}
  const rest = cart?.restaurant_summary

  if (items.length === 0) {
    return (
      <div className="status-page">
        <div className="panel-card status-card">
          <h1>Nothing to check out</h1>
          <p className="muted-text">Add dishes to your cart before checking out.</p>
          <Link to="/restaurants" className="btn btn-primary">
            Browse Restaurants
          </Link>
        </div>
      </div>
    )
  }

  const selectedAddress = savedAddresses.find(
    (a) => String(a.id) === String(selectedAddressId),
  )
  const cityMismatch =
    selectedAddress &&
    rest &&
    selectedAddress.city.trim().toLowerCase() !== rest.city.trim().toLowerCase()

  async function handlePlaceOrder(event) {
    event.preventDefault()
    setErrorMsg('')

    if (!selectedAddressId) {
      setErrorMsg('Please select or add a delivery address.')
      return
    }
    if (cityMismatch) {
      setErrorMsg(
        `${rest.name} only delivers in ${rest.city}. Please select an address in ${rest.city}.`,
      )
      return
    }
    if (!confirmChecked) {
      setErrorMsg('Please confirm your order details before placing the order.')
      return
    }

    setIsPlacing(true)
    try {
      const order = await orderService.checkout({
        address_id: Number(selectedAddressId),
        payment_method: paymentMethod,
        delivery_instructions: deliveryInstructions.trim(),
        idempotency_key: idempotencyKey,
      })

      await refreshCart()
      await refreshNotificationsCount()
      navigate(`/orders/${order.order_number}`, {
        replace: true,
        state: { justPlaced: true },
      })
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not place your order.')
      setErrorMsg(parsed.message)
    } finally {
      setIsPlacing(false)
    }
  }

  return (
    <div className="dashboard-page">
      <div className="page-header">
        <div>
          <span className="eyebrow">Checkout</span>
          <h1>Confirm Order &amp; Payment</h1>
          <p>
            Ordering from <strong>{rest?.name}</strong> ({rest?.area}, {rest?.city})
          </p>
        </div>
        <Link to="/cart" className="btn btn-outline btn-sm">
          &larr; Back to Cart
        </Link>
      </div>

      {errorMsg && (
        <div className="alert alert-error" role="alert">
          {errorMsg}
        </div>
      )}

      <form className="admin-grid" onSubmit={handlePlaceOrder}>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          <section className="panel-card">
            <div className="panel-title-row">
              <div>
                <h2>1. Select Delivery Address</h2>
                <p className="panel-subtitle">
                  Must be within {rest?.city} for delivery from {rest?.name}.
                </p>
              </div>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={openLocationModal}
              >
                + Add / Manage Addresses
              </button>
            </div>

            {savedAddresses.length === 0 ? (
              <p className="muted-text">
                No saved addresses yet. Click &ldquo;+ Add / Manage Addresses&rdquo; above.
              </p>
            ) : (
              <div className="saved-address-list">
                {savedAddresses.map((addr) => {
                  const isSelected = String(addr.id) === String(selectedAddressId)
                  const matchesCity =
                    addr.city.trim().toLowerCase() === rest?.city?.trim().toLowerCase()
                  return (
                    <label
                      key={addr.id}
                      className={`saved-address-card checkout-radio-card ${isSelected ? 'selected' : ''}`}
                    >
                      <div className="saved-address-top">
                        <input
                          type="radio"
                          name="delivery_address"
                          value={addr.id}
                          checked={isSelected}
                          onChange={(e) => setSelectedAddressId(e.target.value)}
                        />
                        <span className="role-badge">{addr.label}</span>
                        {addr.is_default && (
                          <span className="status-pill active">Default</span>
                        )}
                        {!matchesCity && (
                          <span className="status-pill inactive">
                            Outside {rest?.city}
                          </span>
                        )}
                      </div>
                      <p className="saved-address-name">
                        {addr.full_name} &bull; {addr.phone}
                      </p>
                      <p className="saved-address-text">{addr.formatted_address}</p>
                    </label>
                  )
                })}
              </div>
            )}

            <div className="form-field" style={{ marginTop: '1rem' }}>
              <label htmlFor="checkout-instructions">Delivery Instructions (Optional)</label>
              <input
                id="checkout-instructions"
                type="text"
                value={deliveryInstructions}
                onChange={(e) => setDeliveryInstructions(e.target.value)}
                placeholder="e.g. Call on arrival, leave with security"
              />
            </div>
          </section>

          <section className="panel-card">
            <h2>2. Payment Method</h2>
            <p className="panel-subtitle">
              Choose how you would like to pay for this order.
            </p>

            <div className="saved-address-list">
              <label
                className={`saved-address-card checkout-radio-card ${paymentMethod === 'COD' ? 'selected' : ''}`}
              >
                <div className="saved-address-top">
                  <input
                    type="radio"
                    name="payment_method"
                    value="COD"
                    checked={paymentMethod === 'COD'}
                    onChange={(e) => setPaymentMethod(e.target.value)}
                  />
                  <strong>Cash on Delivery (COD)</strong>
                  <span className="status-pill active">Available</span>
                </div>
                <p className="saved-address-text">
                  Pay via cash or UPI directly when your order arrives at your doorstep.
                </p>
              </label>

              <label
                className={`saved-address-card checkout-radio-card ${paymentMethod === 'RAZORPAY' ? 'selected' : ''} ${!paymentConfig.razorpay_enabled ? 'is-disabled-option' : ''}`}
              >
                <div className="saved-address-top">
                  <input
                    type="radio"
                    name="payment_method"
                    value="RAZORPAY"
                    disabled={!paymentConfig.razorpay_enabled}
                    checked={paymentMethod === 'RAZORPAY'}
                    onChange={(e) => setPaymentMethod(e.target.value)}
                  />
                  <strong>Online Payment (Razorpay)</strong>
                  <span
                    className={`status-pill ${paymentConfig.razorpay_enabled ? 'active' : 'inactive'}`}
                  >
                    {paymentConfig.razorpay_enabled ? 'Enabled' : 'Not Configured'}
                  </span>
                </div>
                <p className="saved-address-text">
                  {paymentConfig.razorpay_enabled
                    ? 'Verified server-side with Razorpay signature confirmation.'
                    : 'Configure RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET in backend/.env to enable online gateway payments.'}
                </p>
              </label>
            </div>
          </section>
        </div>

        <section className="panel-card">
          <h2>3. Order Summary</h2>
          <p className="panel-subtitle">
            {items.length} dish{items.length > 1 ? 'es' : ''} &bull; Calculated on server
          </p>

          <div className="checkout-items-mini">
            {items.map((item) => (
              <div key={item.id} className="checkout-mini-row">
                <span>
                  {item.quantity}&times; {item.product.name}
                </span>
                <strong>&#8377;{item.item_subtotal}</strong>
              </div>
            ))}
          </div>

          <dl className="summary-list">
            <div>
              <dt>Item Subtotal</dt>
              <dd>&#8377;{totals.subtotal}</dd>
            </div>
            {Number(totals.discount_amount) > 0 && (
              <div>
                <dt>
                  Coupon ({cart?.coupon_summary?.code})
                </dt>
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
              <dt>Final Payable</dt>
              <dd>&#8377;{totals.final_total}</dd>
            </div>
          </dl>

          <label className="checkbox-row" style={{ marginTop: '1rem' }}>
            <input
              type="checkbox"
              checked={confirmChecked}
              onChange={(e) => setConfirmChecked(e.target.checked)}
            />
            <span>I confirm my delivery address, items, and total of ₹{totals.final_total}.</span>
          </label>

          <button
            type="submit"
            className="btn btn-primary btn-block"
            style={{ marginTop: '1rem' }}
            disabled={isPlacing || cityMismatch || !selectedAddressId}
          >
            {isPlacing
              ? 'Placing Order...'
              : `Place Order • ₹${totals.final_total}`}
          </button>
        </section>
      </form>
    </div>
  )
}
