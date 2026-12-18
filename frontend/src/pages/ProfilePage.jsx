import { useEffect, useState } from 'react'
import { FormField } from '../components/FormField'
import { useAuth } from '../hooks/useAuth'
import { authService } from '../services/authService'
import { extractApiErrors, ROLE_LABELS } from '../utils/authStorage'

export function ProfilePage() {
  const { user, role, updateProfile } = useAuth()

  const [profileForm, setProfileForm] = useState({
    first_name: '',
    last_name: '',
    email: '',
    phone: '',
  })
  const [profileErrors, setProfileErrors] = useState({})
  const [profileStatus, setProfileStatus] = useState({ type: '', text: '' })
  const [isSavingProfile, setIsSavingProfile] = useState(false)

  const [passwordForm, setPasswordForm] = useState({
    old_password: '',
    new_password: '',
    confirm_password: '',
  })
  const [passwordErrors, setPasswordErrors] = useState({})
  const [passwordStatus, setPasswordStatus] = useState({ type: '', text: '' })
  const [isSavingPassword, setIsSavingPassword] = useState(false)

  useEffect(() => {
    if (user) {
      setProfileForm({
        first_name: user.first_name || '',
        last_name: user.last_name || '',
        email: user.email || '',
        phone: user.phone || '',
      })
    }
  }, [user])

  function handleProfileChange(event) {
    const { name, value } = event.target
    setProfileForm((prev) => ({ ...prev, [name]: value }))
    setProfileErrors((prev) => ({ ...prev, [name]: '' }))
    setProfileStatus({ type: '', text: '' })
  }

  async function handleProfileSubmit(event) {
    event.preventDefault()
    setIsSavingProfile(true)
    setProfileStatus({ type: '', text: '' })
    setProfileErrors({})

    try {
      await updateProfile({
        first_name: profileForm.first_name.trim(),
        last_name: profileForm.last_name.trim(),
        email: profileForm.email.trim(),
        phone: profileForm.phone.trim(),
      })
      setProfileStatus({ type: 'success', text: 'Profile updated successfully.' })
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not update profile.')
      setProfileStatus({ type: 'error', text: parsed.message })
      setProfileErrors(parsed.fieldErrors)
    } finally {
      setIsSavingProfile(false)
    }
  }

  function handlePasswordChange(event) {
    const { name, value } = event.target
    setPasswordForm((prev) => ({ ...prev, [name]: value }))
    setPasswordErrors((prev) => ({ ...prev, [name]: '' }))
    setPasswordStatus({ type: '', text: '' })
  }

  async function handlePasswordSubmit(event) {
    event.preventDefault()

    const errors = {}
    if (!passwordForm.old_password) errors.old_password = 'Current password is required.'
    if (!passwordForm.new_password) errors.new_password = 'New password is required.'
    if (passwordForm.new_password !== passwordForm.confirm_password) {
      errors.confirm_password = 'New passwords do not match.'
    }
    if (Object.keys(errors).length > 0) {
      setPasswordErrors(errors)
      return
    }

    setIsSavingPassword(true)
    setPasswordStatus({ type: '', text: '' })
    setPasswordErrors({})

    try {
      await authService.changePassword(passwordForm)
      setPasswordForm({ old_password: '', new_password: '', confirm_password: '' })
      setPasswordStatus({ type: 'success', text: 'Password updated successfully.' })
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not change password.')
      setPasswordStatus({ type: 'error', text: parsed.message })
      setPasswordErrors(parsed.fieldErrors)
    } finally {
      setIsSavingPassword(false)
    }
  }

  return (
    <div className="dashboard-page">
      <div className="page-header">
        <div>
          <span className="role-badge" data-role={role}>
            {ROLE_LABELS[role] || role}
          </span>
          <h1>Account &amp; Security</h1>
          <p>
            Signed in as <strong>@{user?.username}</strong>
          </p>
        </div>
      </div>

      <div className="two-column-grid">
        <section className="panel-card">
          <h2>Profile Details</h2>
          <p className="panel-subtitle">
            Keep your email and phone number current for order and delivery updates.
          </p>

          <form className="auth-form" onSubmit={handleProfileSubmit} noValidate>
            {profileStatus.text && (
              <div
                className={`alert ${profileStatus.type === 'success' ? 'alert-success' : 'alert-error'}`}
                role="alert"
              >
                {profileStatus.text}
              </div>
            )}

            <div className="form-row-2">
              <FormField
                id="profile-first-name"
                name="first_name"
                label="First Name"
                value={profileForm.first_name}
                onChange={handleProfileChange}
                error={profileErrors.first_name}
              />
              <FormField
                id="profile-last-name"
                name="last_name"
                label="Last Name"
                value={profileForm.last_name}
                onChange={handleProfileChange}
                error={profileErrors.last_name}
              />
            </div>

            <FormField
              id="profile-email"
              name="email"
              label="Email Address"
              type="email"
              value={profileForm.email}
              onChange={handleProfileChange}
              required
              error={profileErrors.email}
            />

            <FormField
              id="profile-phone"
              name="phone"
              label="Phone Number"
              type="tel"
              value={profileForm.phone}
              onChange={handleProfileChange}
              error={profileErrors.phone}
            />

            <button
              type="submit"
              className="btn btn-primary"
              disabled={isSavingProfile}
            >
              {isSavingProfile ? 'Saving...' : 'Save Profile'}
            </button>
          </form>
        </section>

        <section className="panel-card">
          <h2>Change Password</h2>
          <p className="panel-subtitle">
            Update your password regularly to keep your account secure.
          </p>

          <form className="auth-form" onSubmit={handlePasswordSubmit} noValidate>
            {passwordStatus.text && (
              <div
                className={`alert ${passwordStatus.type === 'success' ? 'alert-success' : 'alert-error'}`}
                role="alert"
              >
                {passwordStatus.text}
              </div>
            )}

            <FormField
              id="old_password"
              name="old_password"
              label="Current Password"
              type="password"
              value={passwordForm.old_password}
              onChange={handlePasswordChange}
              autoComplete="current-password"
              required
              error={passwordErrors.old_password}
            />

            <FormField
              id="new_password"
              name="new_password"
              label="New Password"
              type="password"
              value={passwordForm.new_password}
              onChange={handlePasswordChange}
              autoComplete="new-password"
              required
              error={passwordErrors.new_password}
            />

            <FormField
              id="confirm_new_password"
              name="confirm_password"
              label="Confirm New Password"
              type="password"
              value={passwordForm.confirm_password}
              onChange={handlePasswordChange}
              autoComplete="new-password"
              required
              error={passwordErrors.confirm_password}
            />

            <button
              type="submit"
              className="btn btn-outline"
              disabled={isSavingPassword}
            >
              {isSavingPassword ? 'Updating...' : 'Update Password'}
            </button>
          </form>
        </section>
      </div>
    </div>
  )
}

