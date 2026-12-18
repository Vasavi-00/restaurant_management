import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { SupportTicketPanel } from '../components/SupportTicketPanel'
import { useAuth } from '../hooks/useAuth'
import { platformService } from '../services/platformService'

export function HelpSupportPage() {
  const { isAuthenticated } = useAuth()
  const [settings, setSettings] = useState(null)

  useEffect(() => {
    platformService
      .getPublicSettings()
      .then(setSettings)
      .catch(() => {})
  }, [])

  return (
    <div className="dashboard-page">
      <div className="page-header">
        <div>
          <span className="eyebrow">Customer Care</span>
          <h1>Help, Support &amp; Policies</h1>
          <p>Answers to common questions about ordering, cancellations, and refunds.</p>
        </div>
        <Link to="/orders" className="btn btn-outline btn-sm">
          Go to My Orders
        </Link>
      </div>

      <div className="two-column-grid">
        <section className="panel-card">
          <h2>Frequently Asked Questions</h2>
          <div className="faq-stack">
            <div>
              <h3>How do I track my active order?</h3>
              <p className="muted-text">
                Open <strong>My Orders</strong> and click <strong>Track Live Order</strong>{' '}
                to see real-time status updates from restaurant confirmation through
                delivery.
              </p>
            </div>
            <div>
              <h3>When can I cancel an order?</h3>
              <p className="muted-text">
                {settings?.cancellation_policy_text ||
                  'Orders can be cancelled while in Order Placed or Restaurant Accepted stage before food preparation begins.'}
              </p>
            </div>
            <div>
              <h3>How are refunds handled?</h3>
              <p className="muted-text">
                If a paid online order is cancelled or rejected by the restaurant, its
                payment status automatically transitions to <strong>Refunded</strong> in
                your Payment History.
              </p>
            </div>
          </div>
        </section>

        <section className="panel-card">
          <h2>Platform Policies &amp; Contact</h2>
          <dl className="summary-list">
            <div>
              <dt>Support Email</dt>
              <dd>{settings?.support_email || 'support@zestora.app'}</dd>
            </div>
            <div>
              <dt>Support Phone</dt>
              <dd>{settings?.support_phone || '+91-80-4000-2026'}</dd>
            </div>
            <div>
              <dt>Privacy Policy</dt>
              <dd>
                {settings?.privacy_policy ||
                  'Customer addresses & orders are isolated and encrypted in transit.'}
              </dd>
            </div>
            <div>
              <dt>Terms of Service</dt>
              <dd>
                {settings?.terms_and_conditions ||
                  'All prices & discounts are verified server-side at checkout.'}
              </dd>
            </div>
          </dl>
        </section>
      </div>

      {isAuthenticated && <SupportTicketPanel />}
    </div>
  )
}
