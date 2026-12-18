import { Link } from 'react-router-dom'

export function NotFoundPage() {
  return (
    <div className="status-page">
      <div className="panel-card status-card">
        <span className="eyebrow">404 &bull; Not Found</span>
        <h1>Page not found</h1>
        <p>The page you are looking for does not exist or was moved.</p>
        <div className="hero-actions">
          <Link to="/" className="btn btn-primary">
            Back to Home
          </Link>
        </div>
      </div>
    </div>
  )
}

