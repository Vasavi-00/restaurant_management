import { useCallback, useEffect, useState } from 'react'
import { platformService } from '../services/platformService'
import { extractApiErrors } from '../utils/authStorage'

export function SupportTicketPanel({ title = 'Raise a Support Ticket / Complaint' }) {
  const [tickets, setTickets] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [form, setForm] = useState({
    category: 'ORDER_ISSUE',
    priority: 'MEDIUM',
    order_number: '',
    subject: '',
    description: '',
  })
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })
  const [isSubmitting, setIsSubmitting] = useState(false)

  const loadTickets = useCallback(async () => {
    setIsLoading(true)
    try {
      const data = await platformService.listMyTickets()
      setTickets(data)
    } catch {
      // ignore
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    loadTickets()
  }, [loadTickets])

  async function handleSubmit(e) {
    e.preventDefault()
    if (!form.subject.trim() || !form.description.trim()) {
      setStatusMsg({ type: 'error', text: 'Please fill in both subject and description.' })
      return
    }
    setIsSubmitting(true)
    setStatusMsg({ type: '', text: '' })
    try {
      const created = await platformService.createTicket(form)
      setTickets((prev) => [created, ...prev])
      setForm({
        category: 'ORDER_ISSUE',
        priority: 'MEDIUM',
        order_number: '',
        subject: '',
        description: '',
      })
      setStatusMsg({
        type: 'success',
        text: `Support ticket ${created.ticket_number} submitted. Our support team will respond shortly.`,
      })
    } catch (error) {
      setStatusMsg({
        type: 'error',
        text: extractApiErrors(error, 'Could not submit support ticket.').message,
      })
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <div className="two-column-grid">
      <section className="panel-card">
        <h2>{title}</h2>
        <p className="panel-subtitle">
          File an issue regarding an order, refund, food quality, or account request.
        </p>

        <form className="auth-form" onSubmit={handleSubmit}>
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
              <label htmlFor="tkt-cat">Category</label>
              <select
                id="tkt-cat"
                value={form.category}
                onChange={(e) => setForm((p) => ({ ...p, category: e.target.value }))}
              >
                <option value="ORDER_ISSUE">Order Issue / Missing Item</option>
                <option value="PAYMENT_REFUND">Payment &amp; Refund</option>
                <option value="DELIVERY_ISSUE">Late / Delivery Issue</option>
                <option value="RESTAURANT_COMPLAINT">Restaurant / Food Quality</option>
                <option value="ACCOUNT_ISSUE">Account / Verification</option>
                <option value="OTHER">Other Inquiry</option>
              </select>
            </div>
            <div className="form-field">
              <label htmlFor="tkt-prio">Priority</label>
              <select
                id="tkt-prio"
                value={form.priority}
                onChange={(e) => setForm((p) => ({ ...p, priority: e.target.value }))}
              >
                <option value="LOW">Low</option>
                <option value="MEDIUM">Medium</option>
                <option value="HIGH">High</option>
                <option value="URGENT">Urgent</option>
              </select>
            </div>
          </div>

          <div className="form-field">
            <label htmlFor="tkt-ord">Order Number (Optional)</label>
            <input
              id="tkt-ord"
              type="text"
              value={form.order_number}
              onChange={(e) => setForm((p) => ({ ...p, order_number: e.target.value }))}
              placeholder="e.g. ZES-20261218-AB12CD"
            />
          </div>

          <div className="form-field">
            <label htmlFor="tkt-sub">Subject</label>
            <input
              id="tkt-sub"
              type="text"
              required
              value={form.subject}
              onChange={(e) => setForm((p) => ({ ...p, subject: e.target.value }))}
              placeholder="Short summary of your issue"
            />
          </div>

          <div className="form-field">
            <label htmlFor="tkt-desc">Description</label>
            <textarea
              id="tkt-desc"
              rows={3}
              required
              value={form.description}
              onChange={(e) => setForm((p) => ({ ...p, description: e.target.value }))}
              placeholder="Describe what happened..."
            />
          </div>

          <button type="submit" className="btn btn-primary" disabled={isSubmitting}>
            {isSubmitting ? 'Submitting...' : 'Submit Support Ticket'}
          </button>
        </form>
      </section>

      <section className="panel-card">
        <h2>My Support Tickets ({tickets.length})</h2>
        {isLoading ? (
          <p className="muted-text">Loading tickets...</p>
        ) : tickets.length === 0 ? (
          <p className="muted-text">You have not submitted any support tickets yet.</p>
        ) : (
          <div className="saved-address-list">
            {tickets.map((t) => (
              <div key={t.id} className="saved-address-card">
                <div className="panel-title-row">
                  <strong>
                    {t.ticket_number} &bull; {t.subject}
                  </strong>
                  <span
                    className={`status-pill ${t.status === 'RESOLVED' || t.status === 'CLOSED' ? 'active' : 'inactive'}`}
                  >
                    {t.status}
                  </span>
                </div>
                <p className="table-subtext">
                  {t.category} &bull; Priority: {t.priority}
                  {t.order_number ? ` • Order ${t.order_number}` : ''}
                </p>
                <p style={{ margin: '0.35rem 0', fontSize: '0.9rem' }}>{t.description}</p>
                {t.resolution_note && (
                  <div className="alert alert-success" style={{ marginTop: '0.4rem' }}>
                    Resolution: {t.resolution_note}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  )
}
