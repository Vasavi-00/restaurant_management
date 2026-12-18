import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { FormField } from '../components/FormField'
import { useAuth } from '../hooks/useAuth'
import { AuthLayout } from '../layouts/AuthLayout'
import { extractApiErrors, getDashboardPath } from '../utils/authStorage'

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()

  const [formData, setFormData] = useState({
    username: '',
    password: '',
  })
  const [fieldErrors, setFieldErrors] = useState({})
  const [errorMessage, setErrorMessage] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  function handleChange(event) {
    const { name, value } = event.target
    setFormData((prev) => ({ ...prev, [name]: value }))
    setFieldErrors((prev) => ({ ...prev, [name]: '' }))
    setErrorMessage('')
  }

  async function handleSubmit(event) {
    event.preventDefault()

    const clientErrors = {}
    if (!formData.username.trim()) {
      clientErrors.username = 'Please enter your username or email.'
    }
    if (!formData.password) {
      clientErrors.password = 'Please enter your password.'
    }
    if (Object.keys(clientErrors).length > 0) {
      setFieldErrors(clientErrors)
      return
    }

    setIsSubmitting(true)
    setErrorMessage('')

    try {
      const loggedInUser = await login({
        username: formData.username.trim(),
        password: formData.password,
      })

      const destination =
        location.state?.from?.pathname || getDashboardPath(loggedInUser)
      navigate(destination, { replace: true })
    } catch (error) {
      const parsed = extractApiErrors(error, 'Invalid credentials. Please try again.')
      setErrorMessage(parsed.message)
      setFieldErrors(parsed.fieldErrors)
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <AuthLayout
      title="Sign in to your account"
      subtitle="Use your username or email address to continue."
      badge="Secure Access"
      footer={
        <div className="stack-xs">
          <p>
            New customer? <Link to="/register">Create a free account</Link>
          </p>
          <p className="table-subtext">
            Staff portals: <Link to="/delivery/login">Delivery Sign In</Link> &bull;{' '}
            <Link to="/admin/login">Admin Portal</Link>
          </p>
        </div>
      }
    >
      <form className="auth-form" onSubmit={handleSubmit} noValidate>
        {errorMessage && (
          <div className="alert alert-error" role="alert">
            {errorMessage}
          </div>
        )}

        <FormField
          id="username"
          name="username"
          label="Username or Email"
          value={formData.username}
          onChange={handleChange}
          placeholder="e.g. alice or alice@example.com"
          autoComplete="username"
          required
          error={fieldErrors.username}
        />

        <FormField
          id="password"
          name="password"
          label="Password"
          type="password"
          value={formData.password}
          onChange={handleChange}
          placeholder="Enter your password"
          autoComplete="current-password"
          required
          error={fieldErrors.password}
        />

        <div className="form-inline-end">
          <Link to="/forgot-password">Forgot password?</Link>
        </div>

        <button
          type="submit"
          className="btn btn-primary btn-block"
          disabled={isSubmitting}
        >
          {isSubmitting ? 'Signing in...' : 'Sign In'}
        </button>
      </form>
    </AuthLayout>
  )
}

