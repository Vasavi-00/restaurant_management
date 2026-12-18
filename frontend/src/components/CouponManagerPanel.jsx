import { useCallback, useEffect, useState } from 'react'
import { orderService } from '../services/orderService'
import { extractApiErrors } from '../utils/authStorage'
import { FormField } from './FormField'

const INITIAL_COUPON = {
  code: '',
  title: '',
  description: '',
  restaurant: '',
  discount_type: 'PERCENTAGE',
  discount_value: '',
  max_discount_amount: '',
  min_order_amount: '199.00',
  usage_limit: '',
  is_active: true,
}

export function CouponManagerPanel({ restaurants = [] }) {
  const [coupons, setCoupons] = useState([])
  const [form, setForm] = useState(INITIAL_COUPON)
  const [isLoading, setIsLoading] = useState(true)
  const [isSaving, setIsSaving] = useState(false)
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })

  const loadCoupons = useCallback(async () => {
    setIsLoading(true)
    try {
      const list = await orderService.adminListCoupons()
      setCoupons(list)
    } catch (error) {
      const parsed = extractApiErrors(error, 'Failed to load coupons.')
      setStatusMsg({ type: 'error', text: parsed.message })
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    loadCoupons()
  }, [loadCoupons])

  async function handleCreate(event) {
    event.preventDefault()
    setIsSaving(true)
    setStatusMsg({ type: '', text: '' })
    try {
      const payload = {
        code: form.code.trim().toUpperCase(),
        title: form.title.trim(),
        description: form.description.trim(),
        restaurant: form.restaurant ? Number(form.restaurant) : null,
        discount_type: form.discount_type,
        discount_value: form.discount_value,
        max_discount_amount: form.max_discount_amount ? form.max_discount_amount : null,
        min_order_amount: form.min_order_amount || '0.00',
        usage_limit: form.usage_limit ? Number(form.usage_limit) : null,
        is_active: Boolean(form.is_active),
      }
      const created = await orderService.adminCreateCoupon(payload)
      setCoupons((prev) => [created, ...prev])
      setForm(INITIAL_COUPON)
      setStatusMsg({ type: 'success', text: `Created coupon ${created.code}.` })
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not create coupon.')
      setStatusMsg({ type: 'error', text: parsed.message })
    } finally {
      setIsSaving(false)
    }
  }

  async function handleToggleActive(coupon) {
    const updated = await orderService.adminUpdateCoupon(coupon.id, {
      is_active: !coupon.is_active,
    })
    setCoupons((prev) => prev.map((c) => (c.id === updated.id ? updated : c)))
  }

  async function handleDelete(id) {
    await orderService.adminDeleteCoupon(id)
    setCoupons((prev) => prev.filter((c) => c.id !== id))
  }

  return (
    <div className="admin-grid">
      <section className="panel-card">
        <h2>Create Coupon / Offer</h2>
        <p className="panel-subtitle">
          Launch platform-wide or restaurant-specific promotional codes.
        </p>

        {statusMsg.text && (
          <div
            className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
            role="alert"
            style={{ marginBottom: '0.85rem' }}
          >
            {statusMsg.text}
          </div>
        )}

        <form className="auth-form" onSubmit={handleCreate}>
          <div className="form-row-2">
            <FormField
              id="cp-code"
              name="code"
              label="Coupon Code"
              value={form.code}
              onChange={(e) => setForm((p) => ({ ...p, code: e.target.value }))}
              placeholder="e.g. ZEST30"
              required
            />
            <FormField
              id="cp-title"
              name="title"
              label="Offer Title"
              value={form.title}
              onChange={(e) => setForm((p) => ({ ...p, title: e.target.value }))}
              placeholder="e.g. 30% Off Up to ₹120"
              required
            />
          </div>

          <FormField
            id="cp-desc"
            name="description"
            label="Description"
            value={form.description}
            onChange={(e) => setForm((p) => ({ ...p, description: e.target.value }))}
            placeholder="Valid on orders above ₹249"
          />

          <div className="form-row-2">
            <div className="form-field">
              <label htmlFor="cp-type">Discount Type</label>
              <select
                id="cp-type"
                value={form.discount_type}
                onChange={(e) =>
                  setForm((p) => ({ ...p, discount_type: e.target.value }))
                }
              >
                <option value="PERCENTAGE">Percentage (%)</option>
                <option value="FIXED">Fixed Amount (₹)</option>
              </select>
            </div>
            <FormField
              id="cp-val"
              name="discount_value"
              label="Discount Value"
              type="number"
              value={form.discount_value}
              onChange={(e) =>
                setForm((p) => ({ ...p, discount_value: e.target.value }))
              }
              required
            />
          </div>

          <div className="form-row-2">
            <FormField
              id="cp-min"
              name="min_order_amount"
              label="Min Order (₹)"
              type="number"
              value={form.min_order_amount}
              onChange={(e) =>
                setForm((p) => ({ ...p, min_order_amount: e.target.value }))
              }
            />
            <FormField
              id="cp-max"
              name="max_discount_amount"
              label="Max Discount Cap (₹)"
              type="number"
              value={form.max_discount_amount}
              onChange={(e) =>
                setForm((p) => ({ ...p, max_discount_amount: e.target.value }))
              }
              placeholder="Optional"
            />
          </div>

          <div className="form-row-2">
            <div className="form-field">
              <label htmlFor="cp-rest">Scope (Restaurant)</label>
              <select
                id="cp-rest"
                value={form.restaurant}
                onChange={(e) =>
                  setForm((p) => ({ ...p, restaurant: e.target.value }))
                }
              >
                <option value="">All Restaurants (Platform-wide)</option>
                {restaurants.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name}
                  </option>
                ))}
              </select>
            </div>
            <FormField
              id="cp-limit"
              name="usage_limit"
              label="Usage Limit (Optional)"
              type="number"
              value={form.usage_limit}
              onChange={(e) =>
                setForm((p) => ({ ...p, usage_limit: e.target.value }))
              }
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={isSaving}>
            {isSaving ? 'Creating...' : 'Create Coupon'}
          </button>
        </form>
      </section>

      <section className="panel-card">
        <div className="panel-title-row">
          <h2>Active &amp; Past Coupons ({coupons.length})</h2>
          <button
            type="button"
            className="btn btn-outline btn-sm"
            onClick={loadCoupons}
            disabled={isLoading}
          >
            Refresh
          </button>
        </div>

        {isLoading ? (
          <p className="muted-text">Loading coupons...</p>
        ) : coupons.length === 0 ? (
          <p className="muted-text">No coupons configured yet.</p>
        ) : (
          <div className="table-scroll" style={{ marginTop: '0.85rem' }}>
            <table className="users-table">
              <thead>
                <tr>
                  <th>Code</th>
                  <th>Discount</th>
                  <th>Used</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {coupons.map((c) => (
                  <tr key={c.id}>
                    <td>
                      <strong>{c.code}</strong>
                      <div className="table-subtext">
                        {c.title} {c.restaurant_name ? `• ${c.restaurant_name}` : ''}
                      </div>
                    </td>
                    <td>
                      {c.discount_type === 'PERCENTAGE'
                        ? `${c.discount_value}%`
                        : `₹${c.discount_value}`}
                      <div className="table-subtext">Min ₹{c.min_order_amount}</div>
                    </td>
                    <td>
                      {c.used_count}
                      {c.usage_limit ? ` / ${c.usage_limit}` : ''}
                    </td>
                    <td>
                      <span
                        className={`status-pill ${c.is_active ? 'active' : 'inactive'}`}
                      >
                        {c.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </td>
                    <td>
                      <div className="table-actions">
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          onClick={() => handleToggleActive(c)}
                        >
                          {c.is_active ? 'Pause' : 'Activate'}
                        </button>
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          onClick={() => handleDelete(c.id)}
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </div>
  )
}
