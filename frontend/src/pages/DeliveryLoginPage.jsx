import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { FormField } from '../components/FormField'
import { useAuth } from '../hooks/useAuth'
import { AuthLayout } from '../layouts/AuthLayout'
import { extractApiErrors, getDashboardPath, ROLES } from '../utils/authStorage'

export function DeliveryLoginPage() {
  const { login, logout } = useAuth()
  const navigate = useNavigate()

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

    const errors = {}
    if (!formData.username.trim()) errors.username = 'Username or email is required.'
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
      if (user.role !== ROLES.DELIVERY) {
        await logout()
        setErrorMessage(
          'This login page is exclusively for Delivery Partners. Please use the main Sign In page for Customer, Restaurant Partner, or Admin accounts.',
        )
        return
      }
      navigate(getDashboardPath(user), { replace: true })
    } catch (error) {
      const parsed = extractApiErrors(error, 'Invalid delivery partner credentials.')
      setErrorMessage(parsed.message)
      setFieldErrors(parsed.fieldErrors)
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <AuthLayout
      title="Delivery Partner Sign In"
      subtitle="Access your delivery dashboard, verification status, active tasks, and earnings."
      badge="Delivery Partner Portal"
      footer={
        <p>
          Want to join our fleet?{' '}
          <Link to="/register?role=delivery">Register as a Delivery Partner</Link>
        </p>
      }
    >
      <form className="auth-form" onSubmit={handleSubmit} noValidate>
        {errorMessage && (
          <div className="alert alert-error" role="alert">
            {errorMessage}
          </div>
        )}

        <FormField
          id="dp-login-username"
          name="username"
          label="Username or Email"
          value={formData.username}
          onChange={handleChange}
          placeholder="e.g. rider_sam or sam@example.com"
          autoComplete="username"
          required
          error={fieldErrors.username}
        />

        <FormField
          id="dp-login-password"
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
          {isSubmitting ? 'Signing in...' : 'Sign In to Delivery Portal'}
        </button>
      </form>
    </AuthLayout>
  )
}
