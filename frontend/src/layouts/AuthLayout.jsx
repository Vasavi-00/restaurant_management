import { Link } from 'react-router-dom'

export function AuthLayout({ title, subtitle, badge, children, footer }) {
  return (
    <section className="auth-page">
      <div className="auth-card-grid">
        <aside className="auth-aside">
          <span className="eyebrow">{badge || 'Discover • Order • Track'}</span>
          <h2>Welcome to Zestora</h2>
          <p>
            One unified platform for customers ordering from local favorites,
            restaurant teams managing menus and orders, and delivery partners.
          </p>
          <ul className="auth-highlights">
            <li>Role-based portals for Customer, Admin &amp; Delivery Partner</li>
            <li>Secure JWT authentication with refresh-token blacklisting</li>
            <li>Saved delivery addresses &amp; real PostgreSQL persistence</li>
          </ul>
          <Link to="/" className="aside-back-link">
            &larr; Back to home
          </Link>
        </aside>

        <div className="auth-form-panel">
          <div className="auth-form-header">
            <h1>{title}</h1>
            <p>{subtitle}</p>
          </div>
          {children}
          {footer && <div className="auth-form-footer">{footer}</div>}
        </div>
      </div>
    </section>
  )
}
