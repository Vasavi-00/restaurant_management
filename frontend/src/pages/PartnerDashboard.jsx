import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { FormField } from '../components/FormField'
import { ProductManagerPanel } from '../components/ProductManagerPanel'
import { SupportTicketPanel } from '../components/SupportTicketPanel'
import { useAuth } from '../hooks/useAuth'
import { useLocationSelector } from '../hooks/useLocationSelector'
import { orderService } from '../services/orderService'
import { restaurantService } from '../services/restaurantService'
import { extractApiErrors } from '../utils/authStorage'

const INITIAL_PARTNER_RESTAURANT = {
  name: '',
  tagline: '',
  description: '',
  cuisine_types: '',
  address: '',
  area: '',
  city: '',
  state: '',
  postal_code: '',
  contact_number: '',
  email: '',
  opening_time: '09:00',
  closing_time: '23:00',
  estimated_delivery_minutes: '30',
  minimum_order_amount: '150.00',
  delivery_fee: '25.00',
  average_cost_for_two: '500',
  is_open: true,
  is_delivery_available: true,
}

const APPROVAL_LABELS = {
  PENDING: 'Pending Admin Approval',
  APPROVED: 'Approved & Live',
  REJECTED: 'Rejected',
  SUSPENDED: 'Suspended',
}

function mapRestaurantToForm(item) {
  return {
    name: item.name || '',
    tagline: item.tagline || '',
    description: item.description || '',
    cuisine_types: item.cuisine_types || '',
    address: item.address || '',
    area: item.area || '',
    city: item.city || '',
    state: item.state || '',
    postal_code: item.postal_code || '',
    contact_number: item.contact_number || '',
    email: item.email || '',
    opening_time: item.opening_time ? item.opening_time.slice(0, 5) : '09:00',
    closing_time: item.closing_time ? item.closing_time.slice(0, 5) : '23:00',
    estimated_delivery_minutes: String(item.estimated_delivery_minutes ?? 30),
    minimum_order_amount: String(item.minimum_order_amount ?? '150.00'),
    delivery_fee: String(item.delivery_fee ?? '25.00'),
    average_cost_for_two: String(item.average_cost_for_two ?? 500),
    is_open: Boolean(item.is_open),
    is_delivery_available: Boolean(item.is_delivery_available),
  }
}

export function PartnerDashboard() {
  const { user } = useAuth()
  const { loadServiceLocations } = useLocationSelector()

  const [activeTab, setActiveTab] = useState('menu')
  const [restaurant, setRestaurant] = useState(null)
  const [partnerOrders, setPartnerOrders] = useState([])
  const [partnerReport, setPartnerReport] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [loadError, setLoadError] = useState('')

  const [form, setForm] = useState(() => ({
    ...INITIAL_PARTNER_RESTAURANT,
    contact_number: user?.phone || '',
    email: user?.email || '',
  }))
  const [logoFile, setLogoFile] = useState(null)
  const [coverFile, setCoverFile] = useState(null)
  const [formErrors, setFormErrors] = useState({})
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })
  const [isSaving, setIsSaving] = useState(false)

  const loadAssignedRestaurant = useCallback(async () => {
    setIsLoading(true)
    setLoadError('')
    try {
      const assigned = await restaurantService.partnerGetMyRestaurant()
      setRestaurant(assigned)
      setForm(mapRestaurantToForm(assigned))
      const [ordersList, reportData] = await Promise.all([
        orderService.partnerListOrders(),
        orderService.getPartnerReportsOverview(),
      ])
      setPartnerOrders(ordersList)
      setPartnerReport(reportData)
    } catch (error) {
      if (error?.response?.status === 404) {
        setRestaurant(null)
      } else {
        const parsed = extractApiErrors(error, 'Failed to load your restaurant.')
        setLoadError(parsed.message)
      }
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    loadAssignedRestaurant()
  }, [loadAssignedRestaurant])

  function handleChange(event) {
    const { name, value, type, checked } = event.target
    setForm((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
    }))
    setFormErrors((prev) => ({ ...prev, [name]: '' }))
    setStatusMsg({ type: '', text: '' })
  }

  async function handleSaveRestaurant(event) {
    event.preventDefault()
    setIsSaving(true)
    setFormErrors({})
    setStatusMsg({ type: '', text: '' })

    try {
      const formData = new FormData()
      Object.entries(form).forEach(([key, val]) => {
        formData.append(key, typeof val === 'boolean' ? String(val) : val)
      })
      if (logoFile) formData.append('logo', logoFile)
      if (coverFile) formData.append('cover_image', coverFile)

      const saved = restaurant
        ? await restaurantService.partnerUpdateMyRestaurant(formData)
        : await restaurantService.partnerRegisterMyRestaurant(formData)

      setRestaurant(saved)
      setForm(mapRestaurantToForm(saved))
      setLogoFile(null)
      setCoverFile(null)
      setStatusMsg({
        type: 'success',
        text: restaurant
          ? `Updated "${saved.name}" settings.`
          : `Submitted "${saved.name}" for Platform Admin approval. You can start adding menu items now.`,
      })
      if (!restaurant) {
        setActiveTab('menu')
      }
      loadServiceLocations()
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not save restaurant details.')
      setStatusMsg({ type: 'error', text: parsed.message })
      setFormErrors(parsed.fieldErrors)
    } finally {
      setIsSaving(false)
    }
  }

  async function handleToggleOpen() {
    if (!restaurant) return
    try {
      const updated = await restaurantService.partnerUpdateMyRestaurant({
        is_open: !restaurant.is_open,
      })
      setRestaurant(updated)
      setForm(mapRestaurantToForm(updated))
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not update open status.')
      setLoadError(parsed.message)
    }
  }

  async function handlePartnerOrderAction(orderNumber, nextStatus) {
    let reason = ''
    if (nextStatus === 'REJECTED') {
      reason = window.prompt('Enter rejection reason for customer:') || 'Items unavailable'
    }
    try {
      const updated = await orderService.partnerUpdateOrderStatus(
        orderNumber,
        nextStatus,
        reason,
      )
      setPartnerOrders((prev) =>
        prev.map((o) => (o.order_number === orderNumber ? updated : o)),
      )
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not update order status.')
      setLoadError(parsed.message)
    }
  }

  if (isLoading) {
    return (
      <div className="page-loader">
        <div className="spinner" />
        <p>Loading your restaurant dashboard...</p>
      </div>
    )
  }

  return (
    <div className="dashboard-page">
      <div className="page-header">
        <div>
          <span className="role-badge" data-role="RESTAURANT">Restaurant Partner Dashboard</span>
          <h1>{restaurant ? restaurant.name : `Welcome, ${user?.first_name || user?.username}`}</h1>
          <p>
            {restaurant
              ? `${restaurant.area}, ${restaurant.city} • ${restaurant.cuisine_types}`
              : 'Complete your restaurant registration to start managing your menu and receiving orders.'}
          </p>
        </div>

        <div className="hero-actions">
          {restaurant && (
            <>
              <button
                type="button"
                className={`btn btn-sm ${restaurant.is_open ? 'btn-outline' : 'btn-primary'}`}
                onClick={handleToggleOpen}
              >
                {restaurant.is_open ? 'Kitchen Open (Click to Close)' : 'Kitchen Closed (Click to Open)'}
              </button>
              <div className="tab-switcher" role="tablist" aria-label="Partner workspace">
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'orders'}
                  className={`tab-btn ${activeTab === 'orders' ? 'active' : ''}`}
                  onClick={() => setActiveTab('orders')}
                >
                  Incoming Orders ({partnerOrders.length})
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'menu'}
                  className={`tab-btn ${activeTab === 'menu' ? 'active' : ''}`}
                  onClick={() => setActiveTab('menu')}
                >
                  Menu Management
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'settings'}
                  className={`tab-btn ${activeTab === 'settings' ? 'active' : ''}`}
                  onClick={() => setActiveTab('settings')}
                >
                  Restaurant Profile
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'sales'}
                  className={`tab-btn ${activeTab === 'sales' ? 'active' : ''}`}
                  onClick={() => setActiveTab('sales')}
                >
                  Sales &amp; Reports
                </button>
                <button
                  type="button"
                  role="tab"
                  aria-selected={activeTab === 'support'}
                  className={`tab-btn ${activeTab === 'support' ? 'active' : ''}`}
                  onClick={() => setActiveTab('support')}
                >
                  Support
                </button>
              </div>
            </>
          )}
          <Link to="/profile" className="btn btn-outline btn-sm">
            Account &amp; Security
          </Link>
        </div>
      </div>

      {loadError && (
        <div className="alert alert-error" role="alert">
          {loadError}
        </div>
      )}

      {restaurant && (
        <div className="stats-cards-row">
          <div className="panel-card mini-stat-card">
            <span className="stat-label">Approval Status</span>
            <strong>{APPROVAL_LABELS[restaurant.approval_status] || restaurant.approval_status}</strong>
          </div>
          <div className="panel-card mini-stat-card">
            <span className="stat-label">Kitchen Status</span>
            <strong className={restaurant.is_open ? 'text-success' : ''}>
              {restaurant.is_open ? 'Accepting Orders' : 'Closed'}
            </strong>
          </div>
          <div className="panel-card mini-stat-card">
            <span className="stat-label">Platform Commission</span>
            <strong>{restaurant.commission_percentage}%</strong>
          </div>
          <div className="panel-card mini-stat-card">
            <span className="stat-label">Hours &amp; ETA</span>
            <strong>
              {restaurant.opening_time?.slice(0, 5)}&ndash;{restaurant.closing_time?.slice(0, 5)}
            </strong>
            <small>{restaurant.estimated_delivery_minutes} mins est. delivery</small>
          </div>
        </div>
      )}

      {restaurant && activeTab === 'orders' ? (
        <section className="panel-card">
          <div className="panel-title-row">
            <div>
              <h2>Orders for {restaurant.name}</h2>
              <p className="panel-subtitle">
                Accept incoming orders, update preparation status, and mark ready for pickup.
              </p>
            </div>
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={loadAssignedRestaurant}
            >
              Refresh Orders
            </button>
          </div>

          {partnerOrders.length === 0 ? (
            <p className="muted-text">No customer orders for {restaurant.name} yet.</p>
          ) : (
            <div className="saved-address-list" style={{ marginTop: '1rem' }}>
              {partnerOrders.map((order) => (
                <div key={order.id} className="saved-address-card">
                  <div className="panel-title-row">
                    <div>
                      <strong>
                        {order.order_number} &bull; ₹{order.final_total}
                      </strong>
                      <p className="table-subtext">
                        Customer: @{order.customer_username} &bull;{' '}
                        {new Date(order.created_at).toLocaleString()}
                        {order.pickup_otp ? ` • Pickup OTP: ${order.pickup_otp}` : ''}
                      </p>
                      <p className="saved-address-text">
                        {order.items
                          .map((i) => `${i.quantity}× ${i.product_name_snapshot}`)
                          .join(', ')}
                      </p>
                    </div>
                    <span className="status-pill active">
                      {order.status.replaceAll('_', ' ')}
                    </span>
                  </div>
                  <div className="saved-address-actions">
                    {order.status === 'PENDING' && (
                      <>
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          onClick={() =>
                            handlePartnerOrderAction(order.order_number, 'CONFIRMED')
                          }
                        >
                          Accept Order
                        </button>
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          onClick={() =>
                            handlePartnerOrderAction(order.order_number, 'REJECTED')
                          }
                        >
                          Reject
                        </button>
                      </>
                    )}
                    {order.status === 'CONFIRMED' && (
                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        onClick={() =>
                          handlePartnerOrderAction(order.order_number, 'PREPARING')
                        }
                      >
                        Start Preparing
                      </button>
                    )}
                    {order.status === 'PREPARING' && (
                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        onClick={() =>
                          handlePartnerOrderAction(
                            order.order_number,
                            'READY_FOR_PICKUP',
                          )
                        }
                      >
                        Mark Ready for Pickup
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>
      ) : restaurant && activeTab === 'sales' ? (
        <div className="menu-workspace-stack">
          <div className="stats-cards-row">
            <div className="panel-card mini-stat-card">
              <span className="stat-label">Gross Sales</span>
              <strong>₹{partnerReport?.kpis?.gross_sales ?? '0.00'}</strong>
              <small>Today: ₹{partnerReport?.kpis?.today_sales ?? '0.00'}</small>
            </div>
            <div className="panel-card mini-stat-card">
              <span className="stat-label">Platform Commission</span>
              <strong>₹{partnerReport?.kpis?.platform_commission ?? '0.00'}</strong>
              <small>Rate: {restaurant.commission_percentage}%</small>
            </div>
            <div className="panel-card mini-stat-card">
              <span className="stat-label">Net Restaurant Payout</span>
              <strong className="text-success">
                ₹{partnerReport?.kpis?.net_payout ?? '0.00'}
              </strong>
            </div>
            <div className="panel-card mini-stat-card">
              <span className="stat-label">Total Orders</span>
              <strong>{partnerReport?.kpis?.total_orders ?? 0}</strong>
              <small>{partnerReport?.kpis?.completed_orders ?? 0} delivered</small>
            </div>
          </div>

          <div className="two-column-grid">
            <section className="panel-card">
              <h2>7-Day Revenue Trend</h2>
              <div className="trend-bars-list">
                {(partnerReport?.sales_trend || []).map((row) => {
                  const maxRev = Math.max(
                    ...(partnerReport?.sales_trend || []).map((d) => Number(d.revenue) || 1),
                    1,
                  )
                  const widthPct = Math.round(((Number(row.revenue) || 0) / maxRev) * 100)
                  return (
                    <div key={row.date} className="trend-bar-row">
                      <span>{row.date}</span>
                      <div className="trend-bar-track">
                        <div className="trend-bar-fill" style={{ width: `${widthPct}%` }} />
                      </div>
                      <strong>
                        ₹{row.revenue} ({row.orders})
                      </strong>
                    </div>
                  )
                })}
              </div>
            </section>

            <section className="panel-card">
              <h2>Top Dishes at {restaurant.name}</h2>
              {!partnerReport?.best_selling_products?.length ? (
                <p className="muted-text">No delivered dishes yet.</p>
              ) : (
                <div className="table-scroll">
                  <table className="users-table">
                    <thead>
                      <tr>
                        <th>Dish</th>
                        <th>Qty Sold</th>
                        <th>Revenue</th>
                      </tr>
                    </thead>
                    <tbody>
                      {partnerReport.best_selling_products.map((d, idx) => (
                        <tr key={`${d.name}-${idx}`}>
                          <td><strong>{d.name}</strong></td>
                          <td>{d.quantity_sold}</td>
                          <td>₹{d.revenue}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </div>
        </div>
      ) : restaurant && activeTab === 'menu' ? (
        <ProductManagerPanel mode="partner" assignedRestaurant={restaurant} />
      ) : restaurant && activeTab === 'support' ? (
        <SupportTicketPanel title="Partner Support & Settlement Inquiry" />
      ) : (
        <section className="panel-card" style={{ maxWidth: '820px' }}>
          <div className="panel-title-row">
            <div>
              <h2>
                {restaurant
                  ? `Edit ${restaurant.name}`
                  : 'Register Your Restaurant'}
              </h2>
              <p className="panel-subtitle">
                {restaurant
                  ? 'Update your restaurant hours, pricing, location, and brand images.'
                  : 'Submit your restaurant details once. A Platform Admin will review and approve it for customers.'}
              </p>
            </div>
          </div>

          <form className="auth-form" onSubmit={handleSaveRestaurant} noValidate>
            {statusMsg.text && (
              <div
                className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
                role="alert"
              >
                {statusMsg.text}
              </div>
            )}

            <FormField
              id="partner-rest-name"
              name="name"
              label="Restaurant Name"
              value={form.name}
              onChange={handleChange}
              placeholder="e.g. Royal Curry Kitchen"
              required
              error={formErrors.name}
            />

            <FormField
              id="partner-rest-tagline"
              name="tagline"
              label="Tagline"
              value={form.tagline}
              onChange={handleChange}
              placeholder="e.g. Homestyle Biryanis & Kebabs"
              error={formErrors.tagline}
            />

            <FormField
              id="partner-rest-cuisines"
              name="cuisine_types"
              label="Cuisine Types"
              value={form.cuisine_types}
              onChange={handleChange}
              placeholder="North Indian, Biryani, Chinese"
              required
              error={formErrors.cuisine_types}
            />

            <div className="form-field">
              <label htmlFor="partner-rest-desc">Description</label>
              <textarea
                id="partner-rest-desc"
                name="description"
                rows="3"
                value={form.description}
                onChange={handleChange}
                placeholder="Tell customers what makes your kitchen special..."
              />
            </div>

            <FormField
              id="partner-rest-address"
              name="address"
              label="Street Address"
              value={form.address}
              onChange={handleChange}
              required
              error={formErrors.address}
            />

            <div className="form-row-2">
              <FormField
                id="partner-rest-area"
                name="area"
                label="Area / Locality"
                value={form.area}
                onChange={handleChange}
                required
                error={formErrors.area}
              />
              <FormField
                id="partner-rest-city"
                name="city"
                label="City"
                value={form.city}
                onChange={handleChange}
                required
                error={formErrors.city}
              />
            </div>

            <div className="form-row-2">
              <FormField
                id="partner-rest-state"
                name="state"
                label="State"
                value={form.state}
                onChange={handleChange}
                required
                error={formErrors.state}
              />
              <FormField
                id="partner-rest-postal"
                name="postal_code"
                label="Postal Code"
                value={form.postal_code}
                onChange={handleChange}
                required
                error={formErrors.postal_code}
              />
            </div>

            <div className="form-row-2">
              <FormField
                id="partner-rest-phone"
                name="contact_number"
                label="Restaurant Phone"
                type="tel"
                value={form.contact_number}
                onChange={handleChange}
                required
                error={formErrors.contact_number}
              />
              <FormField
                id="partner-rest-email"
                name="email"
                label="Restaurant Email"
                type="email"
                value={form.email}
                onChange={handleChange}
                required
                error={formErrors.email}
              />
            </div>

            <div className="form-row-2">
              <FormField
                id="partner-rest-open"
                name="opening_time"
                label="Opening Time"
                type="time"
                value={form.opening_time}
                onChange={handleChange}
                required
                error={formErrors.opening_time}
              />
              <FormField
                id="partner-rest-close"
                name="closing_time"
                label="Closing Time"
                type="time"
                value={form.closing_time}
                onChange={handleChange}
                required
                error={formErrors.closing_time}
              />
            </div>

            <div className="form-row-2">
              <FormField
                id="partner-rest-min-order"
                name="minimum_order_amount"
                label="Min Order (₹)"
                type="number"
                value={form.minimum_order_amount}
                onChange={handleChange}
                error={formErrors.minimum_order_amount}
              />
              <FormField
                id="partner-rest-fee"
                name="delivery_fee"
                label="Delivery Fee (₹)"
                type="number"
                value={form.delivery_fee}
                onChange={handleChange}
                error={formErrors.delivery_fee}
              />
            </div>

            <div className="form-row-2">
              <FormField
                id="partner-rest-eta"
                name="estimated_delivery_minutes"
                label="Prep & Delivery ETA (mins)"
                type="number"
                value={form.estimated_delivery_minutes}
                onChange={handleChange}
                error={formErrors.estimated_delivery_minutes}
              />
              <FormField
                id="partner-rest-cost"
                name="average_cost_for_two"
                label="Avg Cost for Two (₹)"
                type="number"
                value={form.average_cost_for_two}
                onChange={handleChange}
                error={formErrors.average_cost_for_two}
              />
            </div>

            <div className="form-row-2">
              <div className="form-field">
                <label htmlFor="partner-logo">Logo (JPG/PNG/WEBP)</label>
                <input
                  id="partner-logo"
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  onChange={(e) => setLogoFile(e.target.files?.[0] || null)}
                />
                {formErrors.logo && <p className="field-error">{formErrors.logo}</p>}
              </div>
              <div className="form-field">
                <label htmlFor="partner-cover">Cover Photo (JPG/PNG/WEBP)</label>
                <input
                  id="partner-cover"
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  onChange={(e) => setCoverFile(e.target.files?.[0] || null)}
                />
                {formErrors.cover_image && (
                  <p className="field-error">{formErrors.cover_image}</p>
                )}
              </div>
            </div>

            <div className="checkbox-grid">
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  name="is_open"
                  checked={form.is_open}
                  onChange={handleChange}
                />
                <span>Currently Open</span>
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  name="is_delivery_available"
                  checked={form.is_delivery_available}
                  onChange={handleChange}
                />
                <span>Delivery Available</span>
              </label>
            </div>

            <button type="submit" className="btn btn-primary" disabled={isSaving}>
              {isSaving
                ? 'Saving...'
                : restaurant
                  ? 'Save Restaurant Profile'
                  : 'Register My Restaurant'}
            </button>
          </form>
        </section>
      )}
    </div>
  )
}
