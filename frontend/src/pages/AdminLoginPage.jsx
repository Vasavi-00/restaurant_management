import { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { FormField } from '../components/FormField'
import { useAuth } from '../hooks/useAuth'
import { AuthLayout } from '../layouts/AuthLayout'
import { extractApiErrors, getDashboardPath, ROLE_LABELS, ROLES } from '../utils/authStorage'

export function AdminLoginPage() {
  const { user, role, isAuthenticated, login, logout } = useAuth()
  const navigate = useNavigate()

  const [formData, setFormData] = useState({
    username: '',
    password: '',
  })
  const [fieldErrors, setFieldErrors] = useState({})
  const [errorMessage, setErrorMessage] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  if (isAuthenticated && role === ROLES.ADMIN) {
    return <Navigate to="/admin" replace />
  }

  function handleChange(event) {
    const { name, value } = event.target
    setFormData((prev) => ({ ...prev, [name]: value }))
    setFieldErrors((prev) => ({ ...prev, [name]: '' }))
    setErrorMessage('')
  }

  async function handleSubmit(event) {
    event.preventDefault()

    const errors = {}
    if (!formData.username.trim()) errors.username = 'Admin username or email is required.'
    if (!formData.password) errors.password = 'Password is required.'
    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors)
      return
    }

    setIsSubmitting(true)
    setErrorMessage('')

    try {
      const user = await login({
        username: formData.username.trim(),
        password: formData.password,
      })

      if (user.role !== ROLES.ADMIN && !user.is_superuser) {
        await logout()
        setErrorMessage(
          'Access denied: This login portal is restricted strictly to authorized Platform Administrators.',
        )
        return
      }

      navigate(getDashboardPath(user), { replace: true })
    } catch (error) {
      const parsed = extractApiErrors(error, 'Invalid administrator credentials.')
      setErrorMessage(parsed.message)
      setFieldErrors(parsed.fieldErrors)
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <AuthLayout
      title="Platform Admin Sign In"
      subtitle="Restricted command center for marketplace administrators and operations staff."
      badge="Admin Portal"
      footer={
        <p>
          Customer or Partner? <Link to="/login">Go to regular Sign In</Link>
        </p>
      }
    >
      {isAuthenticated && user && (
        <div className="alert alert-error" role="status" style={{ marginBottom: '1rem' }}>
          Currently signed in as <strong>@{user.username}</strong> ({ROLE_LABELS[role] || role}).{' '}
          Signing in below with an Administrator account will switch your session, or you can{' '}
          <button
            type="button"
            className="text-link"
            style={{ background: 'none', border: 'none', padding: 0, cursor: 'pointer' }}
            onClick={() => logout()}
          >
            sign out now
          </button>
          .
        </div>
      )}

      <form className="auth-form" onSubmit={handleSubmit} noValidate>
        {errorMessage && (
          <div className="alert alert-error" role="alert">
            {errorMessage}
          </div>
        )}

        <FormField
          id="admin-login-username"
          name="username"
          label="Administrator Username or Email"
          value={formData.username}
          onChange={handleChange}
          placeholder="e.g. admin"
          autoComplete="username"
          required
          error={fieldErrors.username}
        />

        <FormField
          id="admin-login-password"
          name="password"
          label="Password"
          type="password"
          value={formData.password}
          onChange={handleChange}
          placeholder="Enter your administrator password"
          autoComplete="current-password"
          required
          error={fieldErrors.password}
        />

        <div className="auth-form-row">
          <Link to="/forgot-password" className="text-link">
            Forgot password?
          </Link>
        </div>

        <button
          type="submit"
          className="btn btn-primary btn-block"
          disabled={isSubmitting}
        >
          {isSubmitting ? 'Authenticating...' : 'Sign In to Admin Control Center'}
        </button>
      </form>
    </AuthLayout>
  )
}
