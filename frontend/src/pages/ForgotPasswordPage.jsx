import { useState } from 'react'
import { Link } from 'react-router-dom'
import { FormField } from '../components/FormField'
import { AuthLayout } from '../layouts/AuthLayout'
import { authService } from '../services/authService'
import { extractApiErrors } from '../utils/authStorage'

export function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [fieldError, setFieldError] = useState('')
  const [statusMessage, setStatusMessage] = useState({ type: '', text: '' })
  const [isSubmitting, setIsSubmitting] = useState(false)

  async function handleSubmit(event) {
    event.preventDefault()

    if (!email.trim()) {
      setFieldError('Please enter your email address.')
      return
    }

    setIsSubmitting(true)
    setFieldError('')
    setStatusMessage({ type: '', text: '' })

    try {
      const response = await authService.requestPasswordReset(email.trim())
      setStatusMessage({
        type: 'success',
        text:
          response.detail ||
          'If an active account exists with that email, a password reset link has been sent.',
      })
      setEmail('')
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not process password reset request.')
      setStatusMessage({ type: 'error', text: parsed.message })
      if (parsed.fieldErrors.email) {
        setFieldError(parsed.fieldErrors.email)
      }
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <AuthLayout
      title="Reset your password"
      subtitle="Enter your account email and we will send you a reset link."
      badge="Account Recovery"
      footer={
        <p>
          Remembered your password? <Link to="/login">Back to sign in</Link>
        </p>
      }
    >
      <form className="auth-form" onSubmit={handleSubmit} noValidate>
        {statusMessage.text && (
          <div
            className={`alert ${statusMessage.type === 'success' ? 'alert-success' : 'alert-error'}`}
            role="alert"
          >
            {statusMessage.text}
          </div>
        )}

        <FormField
          id="reset-email"
          name="email"
          label="Email Address"
          type="email"
          value={email}
          onChange={(event) => {
            setEmail(event.target.value)
            setFieldError('')
            setStatusMessage({ type: '', text: '' })
          }}
          placeholder="you@example.com"
          autoComplete="email"
          required
          error={fieldError}
        />

        <button
          type="submit"
          className="btn btn-primary btn-block"
          disabled={isSubmitting}
        >
          {isSubmitting ? 'Sending Reset Link...' : 'Send Reset Link'}
        </button>
      </form>
    </AuthLayout>
  )
}
