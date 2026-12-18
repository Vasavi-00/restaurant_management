import { useState } from 'react'
import { authService } from '../../services/authService'
import { platformService } from '../../services/platformService'
import { extractApiErrors, ROLES } from '../../utils/authStorage'

export function AdminSupportPanel({ tickets, adminUsers, onReload }) {
  const [filters, setFilters] = useState({ status: '', role: '', search: '' })
  const [drafts, setDrafts] = useState({})
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })

  const visibleTickets = tickets.filter((t) => {
    if (filters.status && t.status !== filters.status) return false
    if (filters.role && t.reporter_role !== filters.role) return false
    if (filters.search) {
      const q = filters.search.toLowerCase()
      const hay = `${t.ticket_number} ${t.subject} ${t.reporter_username} ${t.description}`.toLowerCase()
      if (!hay.includes(q)) return false
    }
    return true
  })

  function updateDraft(id, field, val) {
    setDrafts((prev) => ({
      ...prev,
      [id]: { ...(prev[id] || {}), [field]: val },
    }))
  }

  async function saveTicket(ticket) {
    const patch = drafts[ticket.id] || {}
    setStatusMsg({ type: '', text: '' })
    try {
      await platformService.adminUpdateTicket(ticket.id, {
        status: patch.status ?? ticket.status,
        priority: patch.priority ?? ticket.priority,
        assigned_to:
          patch.assigned_to !== undefined
            ? patch.assigned_to === ''
              ? null
              : Number(patch.assigned_to)
            : ticket.assigned_to,
        internal_notes: patch.internal_notes ?? ticket.internal_notes,
        resolution_note: patch.resolution_note ?? ticket.resolution_note,
      })
      setStatusMsg({ type: 'success', text: `Saved ticket ${ticket.ticket_number}.` })
      await onReload()
    } catch (error) {
      setStatusMsg({
        type: 'error',
        text: extractApiErrors(error, 'Failed to update ticket.').message,
      })
    }
  }

  return (
    <section className="panel-card">
      <div className="panel-title-row">
        <div>
          <h2>Centralized Complaints &amp; Support ({visibleTickets.length})</h2>
          <p className="panel-subtitle">
            Resolve Customer, Restaurant Partner, and Delivery Partner disputes, complaints, and refunds.
          </p>
        </div>
        <div className="table-actions">
          <input
            type="text"
            className="inline-table-input"
            placeholder="Search ticket # or user..."
            value={filters.search}
            onChange={(e) => setFilters((p) => ({ ...p, search: e.target.value }))}
          />
          <select
            className="inline-table-input"
            value={filters.role}
            onChange={(e) => setFilters((p) => ({ ...p, role: e.target.value }))}
          >
            <option value="">All Roles</option>
            <option value="CUSTOMER">Customers</option>
            <option value="RESTAURANT">Restaurants</option>
            <option value="DELIVERY">Delivery Partners</option>
          </select>
          <select
            className="inline-table-input"
            value={filters.status}
            onChange={(e) => setFilters((p) => ({ ...p, status: e.target.value }))}
          >
            <option value="">All Statuses</option>
            <option value="OPEN">Open</option>
            <option value="IN_PROGRESS">In Progress</option>
            <option value="WAITING_FOR_RESPONSE">Waiting for Response</option>
            <option value="RESOLVED">Resolved</option>
            <option value="CLOSED">Closed</option>
          </select>
        </div>
      </div>

      {statusMsg.text && (
        <div
          className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
          role="alert"
          style={{ marginTop: '0.75rem' }}
        >
          {statusMsg.text}
        </div>
      )}

      {visibleTickets.length === 0 ? (
        <p className="muted-text" style={{ marginTop: '1rem' }}>No support tickets match the current filter.</p>
      ) : (
        <div className="saved-address-list" style={{ marginTop: '1rem' }}>
          {visibleTickets.map((t) => {
            const d = drafts[t.id] || {}
            return (
              <div key={t.id} className="saved-address-card">
                <div className="panel-title-row">
                  <div>
                    <strong>
                      {t.ticket_number} &bull; {t.subject}
                    </strong>
                    <div className="table-subtext">
                      @{t.reporter_username} ({t.reporter_role}) &bull; {t.category} &bull; Priority:{' '}
                      {t.priority}
                      {t.order_number ? ` • Order ${t.order_number}` : ''}
                    </div>
                  </div>
                  <span className={`status-pill ${t.status === 'RESOLVED' || t.status === 'CLOSED' ? 'active' : 'inactive'}`}>
                    {t.status}
                  </span>
                </div>
                <p style={{ margin: '0.5rem 0', fontSize: '0.92rem' }}>{t.description}</p>

                <div className="form-row-2" style={{ marginTop: '0.5rem' }}>
                  <select
                    className="inline-table-input"
                    value={d.status ?? t.status}
                    onChange={(e) => updateDraft(t.id, 'status', e.target.value)}
                  >
                    <option value="OPEN">Open</option>
                    <option value="IN_PROGRESS">In Progress</option>
                    <option value="WAITING_FOR_RESPONSE">Waiting for Response</option>
                    <option value="RESOLVED">Resolved</option>
                    <option value="CLOSED">Closed</option>
                  </select>
                  <select
                    className="inline-table-input"
                    value={d.assigned_to ?? (t.assigned_to || '')}
                    onChange={(e) => updateDraft(t.id, 'assigned_to', e.target.value)}
                  >
                    <option value="">Unassigned</option>
                    {adminUsers.map((adm) => (
                      <option key={adm.id} value={adm.id}>
                        Assign: @{adm.username}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-row-2" style={{ marginTop: '0.5rem' }}>
                  <input
                    type="text"
                    className="inline-table-input"
                    placeholder="Internal staff notes (hidden from user)..."
                    value={d.internal_notes ?? t.internal_notes ?? ''}
                    onChange={(e) => updateDraft(t.id, 'internal_notes', e.target.value)}
                  />
                  <input
                    type="text"
                    className="inline-table-input"
                    placeholder="Resolution note sent to user..."
                    value={d.resolution_note ?? t.resolution_note ?? ''}
                    onChange={(e) => updateDraft(t.id, 'resolution_note', e.target.value)}
                  />
                </div>

                <div className="saved-address-actions" style={{ marginTop: '0.5rem' }}>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => saveTicket(t)}
                  >
                    Save Ticket Update
                  </button>
                </div>
              </div>
            )
          })}
        </div>
      )}
    </section>
  )
}

export function AdminReviewsPanel({ reviews, onReload }) {
  const [reasonMap, setReasonMap] = useState({})
  const [filterMode, setFilterMode] = useState('ALL')
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })

  const visibleReviews = reviews.filter((r) => {
    if (filterMode === 'REPORTED') return r.is_reported
    if (filterMode === 'HIDDEN') return r.is_hidden
    return true
  })

  async function handleModerate(review, hide) {
    const reason = (reasonMap[review.id] || '').trim()
    if (hide && !reason) {
      setStatusMsg({
        type: 'error',
        text: 'Please provide a moderation reason before hiding a review.',
      })
      return
    }
    setStatusMsg({ type: '', text: '' })
    try {
      await platformService.adminModerateReview(
        review.id,
        hide,
        reason || 'Restored by Platform Admin',
      )
      setStatusMsg({
        type: 'success',
        text: `Review #${review.id} ${hide ? 'hidden' : 'restored'} and restaurant average rating recalculated.`,
      })
      await onReload()
    } catch (error) {
      setStatusMsg({
        type: 'error',
        text: extractApiErrors(error, 'Failed to moderate review.').message,
      })
    }
  }

  return (
    <section className="panel-card">
      <div className="panel-title-row">
        <div>
          <h2>Customer Reviews &amp; Policy Moderation ({visibleReviews.length})</h2>
          <p className="panel-subtitle">
            Inspect customer ratings, investigate reported content, and record moderation reasons.
          </p>
        </div>
        <select
          className="inline-table-input"
          value={filterMode}
          onChange={(e) => setFilterMode(e.target.value)}
        >
          <option value="ALL">All Reviews</option>
          <option value="REPORTED">Reported Only</option>
          <option value="HIDDEN">Hidden Only</option>
        </select>
      </div>

      {statusMsg.text && (
        <div
          className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
          role="alert"
          style={{ marginTop: '0.75rem' }}
        >
          {statusMsg.text}
        </div>
      )}

      {visibleReviews.length === 0 ? (
        <p className="muted-text" style={{ marginTop: '1rem' }}>No reviews found for this filter.</p>
      ) : (
        <div className="saved-address-list" style={{ marginTop: '1rem' }}>
          {visibleReviews.map((rev) => (
            <div key={rev.id} className="saved-address-card">
              <div className="panel-title-row">
                <div>
                  <strong>
                    {rev.restaurant_name} &bull; {rev.rating}★ by {rev.customer_name}
                  </strong>
                  <div className="table-subtext">
                    Order {rev.order_number} &bull; {new Date(rev.created_at).toLocaleString()}
                  </div>
                </div>
                <div className="table-actions">
                  {rev.is_reported && <span className="status-pill inactive">REPORTED</span>}
                  <span className={`status-pill ${rev.is_hidden ? 'inactive' : 'active'}`}>
                    {rev.is_hidden ? 'HIDDEN' : 'VISIBLE'}
                  </span>
                </div>
              </div>
              <p style={{ margin: '0.45rem 0' }}>{rev.comment || '(No text comment)'}</p>
              {rev.report_reason && (
                <p className="table-subtext">Report reason: {rev.report_reason}</p>
              )}
              {rev.moderation_reason && (
                <p className="table-subtext">Moderation note: {rev.moderation_reason}</p>
              )}

              <div className="saved-address-actions" style={{ marginTop: '0.5rem' }}>
                <input
                  type="text"
                  className="inline-table-input"
                  style={{ maxWidth: '280px' }}
                  placeholder="Moderation reason..."
                  value={reasonMap[rev.id] ?? ''}
                  onChange={(e) =>
                    setReasonMap((p) => ({ ...p, [rev.id]: e.target.value }))
                  }
                />
                {!rev.is_hidden ? (
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    onClick={() => handleModerate(rev, true)}
                  >
                    Hide Review
                  </button>
                ) : (
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={() => handleModerate(rev, false)}
                  >
                    Restore Review
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </section>
  )
}

export function AdminNotificationsPanel({ recentNotifications, onReload }) {
  const [form, setForm] = useState({ target_role: 'ALL', title: '', message: '' })
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })
  const [isSending, setIsSending] = useState(false)

  async function handleSend(e) {
    e.preventDefault()
    setIsSending(true)
    setStatusMsg({ type: '', text: '' })
    try {
      const res = await platformService.adminBroadcastAnnouncement(form)
      setStatusMsg({
        type: 'success',
        text: `Sent "${res.title}" to ${res.recipients_count} ${res.target_role} user(s).`,
      })
      setForm({ target_role: 'ALL', title: '', message: '' })
      await onReload()
    } catch (error) {
      setStatusMsg({
        type: 'error',
        text: extractApiErrors(error, 'Failed to send broadcast.').message,
      })
    } finally {
      setIsSending(false)
    }
  }

  return (
    <div className="admin-grid">
      <section className="panel-card">
        <h2>Broadcast Platform Announcement</h2>
        <p className="panel-subtitle">
          Send an immediate in-app announcement to Customers, Restaurant Partners, Riders, or Everyone.
        </p>

        <form className="auth-form" onSubmit={handleSend}>
          {statusMsg.text && (
            <div
              className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
              role="alert"
            >
              {statusMsg.text}
            </div>
          )}

          <div className="form-field">
            <label htmlFor="ann-target">Target Audience</label>
            <select
              id="ann-target"
              value={form.target_role}
              onChange={(e) => setForm((p) => ({ ...p, target_role: e.target.value }))}
            >
              <option value="ALL">All Active Users</option>
              <option value="CUSTOMER">Customers Only</option>
              <option value="RESTAURANT">Restaurant Partners Only</option>
              <option value="DELIVERY">Delivery Partners Only</option>
            </select>
          </div>

          <div className="form-field">
            <label htmlFor="ann-title">Title</label>
            <input
              id="ann-title"
              type="text"
              required
              value={form.title}
              onChange={(e) => setForm((p) => ({ ...p, title: e.target.value }))}
              placeholder="e.g. Weekend Zero Delivery Fee Festival!"
            />
          </div>

          <div className="form-field">
            <label htmlFor="ann-message">Message</label>
            <textarea
              id="ann-message"
              rows={3}
              required
              value={form.message}
              onChange={(e) => setForm((p) => ({ ...p, message: e.target.value }))}
              placeholder="Announcement details..."
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={isSending}>
            {isSending ? 'Sending...' : 'Send Announcement'}
          </button>
        </form>
      </section>

      <section className="panel-card">
        <h2>Recent Platform Notifications ({recentNotifications.length})</h2>
        {recentNotifications.length === 0 ? (
          <p className="muted-text">No notifications sent yet.</p>
        ) : (
          <div className="table-scroll">
            <table className="users-table">
              <thead>
                <tr>
                  <th>Recipient</th>
                  <th>Type &amp; Message</th>
                  <th>Time</th>
                </tr>
              </thead>
              <tbody>
                {recentNotifications.slice(0, 20).map((n) => (
                  <tr key={n.id}>
                    <td>
                      <strong>@{n.username}</strong>
                      <div className="table-subtext">{n.role}</div>
                    </td>
                    <td>
                      <strong>{n.title}</strong>
                      <div className="table-subtext">{n.message}</div>
                    </td>
                    <td>{new Date(n.created_at).toLocaleString()}</td>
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

export function AdminSettingsAndAuditPanel({
  platformSettings,
  settingHistory,
  auditLogs,
  users,
  currentUser,
  onReload,
}) {
  const [form, setForm] = useState(platformSettings || {})
  const [logoFile, setLogoFile] = useState(null)
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })
  const [auditSearch, setAuditSearch] = useState('')
  const [isSaving, setIsSaving] = useState(false)

  const currentForm = {
    platform_name: form.platform_name ?? platformSettings?.platform_name ?? 'Zestora',
    support_email: form.support_email ?? platformSettings?.support_email ?? '',
    support_phone: form.support_phone ?? platformSettings?.support_phone ?? '',
    default_commission_percentage:
      form.default_commission_percentage ?? platformSettings?.default_commission_percentage ?? '15.00',
    base_delivery_fee: form.base_delivery_fee ?? platformSettings?.base_delivery_fee ?? '30.00',
    free_delivery_min_order:
      form.free_delivery_min_order ?? platformSettings?.free_delivery_min_order ?? '499.00',
    gst_percentage: form.gst_percentage ?? platformSettings?.gst_percentage ?? '5.00',
    platform_fee: form.platform_fee ?? platformSettings?.platform_fee ?? '5.00',
    cancellation_window_minutes:
      form.cancellation_window_minutes ?? platformSettings?.cancellation_window_minutes ?? 5,
    delivery_assignment_timeout_minutes:
      form.delivery_assignment_timeout_minutes ??
      platformSettings?.delivery_assignment_timeout_minutes ??
      10,
    allow_cod:
      form.allow_cod !== undefined ? form.allow_cod : (platformSettings?.allow_cod ?? true),
    allow_online_payment:
      form.allow_online_payment !== undefined
        ? form.allow_online_payment
        : (platformSettings?.allow_online_payment ?? true),
    cancellation_policy_text:
      form.cancellation_policy_text ?? platformSettings?.cancellation_policy_text ?? '',
    terms_and_conditions:
      form.terms_and_conditions ?? platformSettings?.terms_and_conditions ?? '',
    privacy_policy: form.privacy_policy ?? platformSettings?.privacy_policy ?? '',
  }

  async function handleSaveSettings(e) {
    e.preventDefault()
    setIsSaving(true)
    setStatusMsg({ type: '', text: '' })
    try {
      const fd = new FormData()
      Object.entries(currentForm).forEach(([k, v]) => {
        fd.append(k, typeof v === 'boolean' ? String(v) : String(v))
      })
      if (logoFile) fd.append('logo', logoFile)
      await platformService.adminUpdateSettings(fd)
      setLogoFile(null)
      setStatusMsg({
        type: 'success',
        text: 'Platform settings saved and recorded in Setting History & Audit Log.',
      })
      await onReload()
    } catch (error) {
      setStatusMsg({
        type: 'error',
        text: extractApiErrors(error, 'Could not update platform settings.').message,
      })
    } finally {
      setIsSaving(false)
    }
  }

  async function handleAdminLevelChange(adm, newLevel) {
    try {
      await authService.updateUser(adm.id, { admin_level: newLevel })
      await onReload()
    } catch (error) {
      setStatusMsg({
        type: 'error',
        text: extractApiErrors(error, 'Could not update admin staff level.').message,
      })
    }
  }

  const adminStaff = users.filter((u) => u.is_superuser || u.role === ROLES.ADMIN)
  const visibleLogs = auditLogs.filter((l) => {
    if (!auditSearch.trim()) return true
    const q = auditSearch.toLowerCase()
    return `${l.action} ${l.target_type} ${l.target_id} ${l.description} ${l.actor_username}`
      .toLowerCase()
      .includes(q)
  })

  return (
    <div className="menu-workspace-stack">
      <div className="admin-grid">
        <section className="panel-card">
          <h2>Platform Settings &amp; Policies</h2>
          <p className="panel-subtitle">
            Global configuration for branding, fees, GST, commission defaults, COD/online toggle, and policies.
          </p>

          <form className="auth-form" onSubmit={handleSaveSettings}>
            {statusMsg.text && (
              <div
                className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
                role="alert"
              >
                {statusMsg.text}
              </div>
            )}

            <div className="form-row-2">
              <div className="form-field">
                <label>Platform Name</label>
                <input
                  type="text"
                  value={currentForm.platform_name}
                  onChange={(e) => setForm((p) => ({ ...p, platform_name: e.target.value }))}
                />
              </div>
              <div className="form-field">
                <label>Platform Logo (Optional)</label>
                <input
                  type="file"
                  accept="image/*"
                  onChange={(e) => setLogoFile(e.target.files?.[0] || null)}
                />
              </div>
            </div>

            <div className="form-row-2">
              <div className="form-field">
                <label>Support Email</label>
                <input
                  type="email"
                  value={currentForm.support_email}
                  onChange={(e) => setForm((p) => ({ ...p, support_email: e.target.value }))}
                />
              </div>
              <div className="form-field">
                <label>Support Phone</label>
                <input
                  type="text"
                  value={currentForm.support_phone}
                  onChange={(e) => setForm((p) => ({ ...p, support_phone: e.target.value }))}
                />
              </div>
            </div>

            <div className="form-row-3">
              <div className="form-field">
                <label>Default Commission %</label>
                <input
                  type="number"
                  step="0.5"
                  value={currentForm.default_commission_percentage}
                  onChange={(e) =>
                    setForm((p) => ({ ...p, default_commission_percentage: e.target.value }))
                  }
                />
              </div>
              <div className="form-field">
                <label>GST %</label>
                <input
                  type="number"
                  step="0.5"
                  value={currentForm.gst_percentage}
                  onChange={(e) => setForm((p) => ({ ...p, gst_percentage: e.target.value }))}
                />
              </div>
              <div className="form-field">
                <label>Platform Fee (₹)</label>
                <input
                  type="number"
                  step="0.5"
                  value={currentForm.platform_fee}
                  onChange={(e) => setForm((p) => ({ ...p, platform_fee: e.target.value }))}
                />
              </div>
            </div>

            <div className="form-row-3">
              <div className="form-field">
                <label>Base Delivery Fee (₹)</label>
                <input
                  type="number"
                  step="1"
                  value={currentForm.base_delivery_fee}
                  onChange={(e) => setForm((p) => ({ ...p, base_delivery_fee: e.target.value }))}
                />
              </div>
              <div className="form-field">
                <label>Cancel Window (mins)</label>
                <input
                  type="number"
                  value={currentForm.cancellation_window_minutes}
                  onChange={(e) =>
                    setForm((p) => ({ ...p, cancellation_window_minutes: e.target.value }))
                  }
                />
              </div>
              <div className="form-field">
                <label>Rider Accept Timeout (m)</label>
                <input
                  type="number"
                  value={currentForm.delivery_assignment_timeout_minutes}
                  onChange={(e) =>
                    setForm((p) => ({
                      ...p,
                      delivery_assignment_timeout_minutes: e.target.value,
                    }))
                  }
                />
              </div>
            </div>

            <div className="checkbox-row">
              <label className="checkbox-pill">
                <input
                  type="checkbox"
                  checked={Boolean(currentForm.allow_cod)}
                  onChange={(e) => setForm((p) => ({ ...p, allow_cod: e.target.checked }))}
                />
                <span>Allow Cash on Delivery</span>
              </label>
              <label className="checkbox-pill">
                <input
                  type="checkbox"
                  checked={Boolean(currentForm.allow_online_payment)}
                  onChange={(e) =>
                    setForm((p) => ({ ...p, allow_online_payment: e.target.checked }))
                  }
                />
                <span>Allow Online Payment (Razorpay)</span>
              </label>
            </div>

            <div className="form-field">
              <label>Cancellation Policy</label>
              <textarea
                rows={2}
                value={currentForm.cancellation_policy_text}
                onChange={(e) =>
                  setForm((p) => ({ ...p, cancellation_policy_text: e.target.value }))
                }
              />
            </div>

            <div className="form-field">
              <label>Terms &amp; Conditions</label>
              <textarea
                rows={2}
                value={currentForm.terms_and_conditions}
                onChange={(e) =>
                  setForm((p) => ({ ...p, terms_and_conditions: e.target.value }))
                }
              />
            </div>

            <div className="form-field">
              <label>Privacy Policy</label>
              <textarea
                rows={2}
                value={currentForm.privacy_policy}
                onChange={(e) => setForm((p) => ({ ...p, privacy_policy: e.target.value }))}
              />
            </div>

            <button type="submit" className="btn btn-primary" disabled={isSaving}>
              {isSaving ? 'Saving Settings...' : 'Save Platform Settings'}
            </button>
          </form>
        </section>

        <div className="menu-workspace-stack">
          <section className="panel-card">
            <h2>Admin Staff &amp; Permission Levels ({adminStaff.length})</h2>
            <p className="panel-subtitle">
              Manage authorized administrators (use &ldquo;All Users&rdquo; to create new admins).
            </p>
            <div className="table-scroll">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>Admin</th>
                    <th>Permission Level</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {adminStaff.map((adm) => (
                    <tr key={adm.id}>
                      <td>
                        <strong>@{adm.username}</strong>
                        <div className="table-subtext">{adm.email}</div>
                      </td>
                      <td>
                        <select
                          className="inline-table-input"
                          value={adm.admin_level || 'SUPERADMIN'}
                          disabled={adm.id === currentUser?.id}
                          onChange={(e) => handleAdminLevelChange(adm, e.target.value)}
                        >
                          <option value="SUPERADMIN">Super Admin</option>
                          <option value="OPERATIONS">Operations Manager</option>
                          <option value="SUPPORT">Support &amp; Moderation</option>
                        </select>
                      </td>
                      <td>
                        <span className={`status-pill ${adm.is_active ? 'active' : 'inactive'}`}>
                          {adm.is_active ? 'Active' : 'Disabled'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="panel-card">
            <h2>Setting Change History ({settingHistory.length})</h2>
            {settingHistory.length === 0 ? (
              <p className="muted-text">No setting modifications recorded yet.</p>
            ) : (
              <div className="saved-address-list">
                {settingHistory.slice(0, 8).map((entry) => (
                  <div key={entry.id} className="saved-address-card">
                    <strong>@{entry.changed_by_username}</strong>{' '}
                    <span className="table-subtext">
                      ({new Date(entry.created_at).toLocaleString()})
                    </span>
                    <div className="table-subtext" style={{ marginTop: '0.25rem' }}>
                      {Object.entries(entry.changes || {})
                        .map(([k, v]) => `${k}: ${v.from} → ${v.to}`)
                        .join(' • ')}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      </div>

      <section className="panel-card">
        <div className="panel-title-row">
          <div>
            <h2>Administrative Audit Trail ({visibleLogs.length})</h2>
            <p className="panel-subtitle">
              Immutable security log recording approvals, suspensions, overrides, settlements, refunds, and settings changes.
            </p>
          </div>
          <input
            type="text"
            className="inline-table-input"
            style={{ maxWidth: '260px' }}
            placeholder="Filter audit logs..."
            value={auditSearch}
            onChange={(e) => setAuditSearch(e.target.value)}
          />
        </div>

        {visibleLogs.length === 0 ? (
          <p className="muted-text" style={{ marginTop: '0.75rem' }}>No audit entries recorded yet.</p>
        ) : (
          <div className="table-scroll" style={{ marginTop: '0.75rem' }}>
            <table className="users-table">
              <thead>
                <tr>
                  <th>Action</th>
                  <th>Actor</th>
                  <th>Target</th>
                  <th>Details</th>
                  <th>Timestamp</th>
                </tr>
              </thead>
              <tbody>
                {visibleLogs.slice(0, 50).map((log) => (
                  <tr key={log.id}>
                    <td><span className="status-pill active">{log.action}</span></td>
                    <td>@{log.actor_username}</td>
                    <td>
                      {log.target_type} #{log.target_id}
                    </td>
                    <td>{log.description}</td>
                    <td>{new Date(log.created_at).toLocaleString()}</td>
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
