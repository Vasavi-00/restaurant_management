import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { FormField } from '../components/FormField'
import { AuthLayout } from '../layouts/AuthLayout'
import { authService } from '../services/authService'
import { extractApiErrors } from '../utils/authStorage'

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams()
  const uid = searchParams.get('uid') || ''
  const token = searchParams.get('token') || ''

  const [formData, setFormData] = useState({
    new_password: '',
    confirm_password: '',
  })
  const [fieldErrors, setFieldErrors] = useState({})
  const [statusMessage, setStatusMessage] = useState({ type: '', text: '' })
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isDone, setIsDone] = useState(false)

  const hasValidLinkParams = Boolean(uid && token)

  function handleChange(event) {
    const { name, value } = event.target
    setFormData((prev) => ({ ...prev, [name]: value }))
    setFieldErrors((prev) => ({ ...prev, [name]: '' }))
    setStatusMessage({ type: '', text: '' })
  }

  async function handleSubmit(event) {
    event.preventDefault()

    const errors = {}
    if (!formData.new_password) {
      errors.new_password = 'New password is required.'
    } else if (formData.new_password.length < 8) {
      errors.new_password = 'Password must be at least 8 characters.'
    }
    if (formData.new_password !== formData.confirm_password) {
      errors.confirm_password = 'Passwords do not match.'
    }
    if (Object.keys(errors).length > 0) {
      setFieldErrors(errors)
      return
    }

    setIsSubmitting(true)
    setFieldErrors({})
    setStatusMessage({ type: '', text: '' })

    try {
      const response = await authService.confirmPasswordReset({
        uid,
        token,
        new_password: formData.new_password,
        confirm_password: formData.confirm_password,
      })
      setStatusMessage({
        type: 'success',
        text: response.detail || 'Password reset successfully.',
      })
      setIsDone(true)
      setFormData({ new_password: '', confirm_password: '' })
    } catch (error) {
      const parsed = extractApiErrors(
        error,
        'This password reset link is invalid or expired.',
      )
      setStatusMessage({ type: 'error', text: parsed.message })
      setFieldErrors(parsed.fieldErrors)
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <AuthLayout
      title="Choose a new password"
      subtitle="Enter a strong new password for your Zestora account."
      badge="Password Reset"
      footer={
        <p>
          Need a fresh reset link? <Link to="/forgot-password">Request another</Link>
        </p>
      }
    >
      {!hasValidLinkParams ? (
        <div className="auth-form">
          <div className="alert alert-error" role="alert">
            This password reset link is missing required parameters. Please request a new reset link.
          </div>
          <Link to="/forgot-password" className="btn btn-primary btn-block">
            Request Password Reset
          </Link>
        </div>
      ) : (
        <form className="auth-form" onSubmit={handleSubmit} noValidate>
          {statusMessage.text && (
            <div
              className={`alert ${statusMessage.type === 'success' ? 'alert-success' : 'alert-error'}`}
              role="alert"
            >
              {statusMessage.text}
            </div>
          )}

          {isDone ? (
            <Link to="/login" className="btn btn-primary btn-block">
              Proceed to Sign In
            </Link>
          ) : (
            <>
              <FormField
                id="reset-new-password"
                name="new_password"
                label="New Password"
                type="password"
                value={formData.new_password}
                onChange={handleChange}
                placeholder="At least 8 characters"
                autoComplete="new-password"
                required
                error={fieldErrors.new_password}
              />

              <FormField
                id="reset-confirm-password"
                name="confirm_password"
                label="Confirm New Password"
                type="password"
                value={formData.confirm_password}
                onChange={handleChange}
                placeholder="Re-enter your new password"
                autoComplete="new-password"
                required
                error={fieldErrors.confirm_password}
              />

              <button
                type="submit"
                className="btn btn-primary btn-block"
                disabled={isSubmitting}
              >
                {isSubmitting ? 'Resetting Password...' : 'Reset Password'}
              </button>
            </>
          )}
        </form>
      )}
    </AuthLayout>
  )
}
