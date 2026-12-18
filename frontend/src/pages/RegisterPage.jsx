import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { FormField } from '../components/FormField'
import { useAuth } from '../hooks/useAuth'
import { AuthLayout } from '../layouts/AuthLayout'
import { extractApiErrors, getDashboardPath } from '../utils/authStorage'

const ACCOUNT_TYPES = [
  {
    id: 'customer',
    label: 'Customer',
    title: 'Create your customer account',
    subtitle: 'Browse local restaurants, save addresses, and order food.',
    badge: 'Customer Portal',
  },
  {
    id: 'partner',
    label: 'Restaurant Partner',
    title: 'Register as a Restaurant Partner',
    subtitle: 'Onboard your restaurant, manage your menu, and grow sales.',
    badge: 'Restaurant Partner Portal',
  },
  {
    id: 'delivery',
    label: 'Delivery Partner',
    title: 'Apply as a Delivery Partner',
    subtitle: 'Submit your KYC, vehicle & bank details. Go online once approved.',
    badge: 'Delivery Partner Portal',
  },
]

export function RegisterPage() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()

  const initialType = searchParams.get('role')
  const validInitialType = ACCOUNT_TYPES.some((t) => t.id === initialType)
    ? initialType
    : 'customer'

  const [accountType, setAccountType] = useState(validInitialType)
  const [formData, setFormData] = useState({
    username: '',
    email: '',
    first_name: '',
    last_name: '',
    phone: '',
    password: '',
    confirm_password: '',
    date_of_birth: '',
    residential_address: '',
    city: '',
    vehicle_type: 'BIKE',
    vehicle_number: '',
    license_number: '',
    id_document_type: 'AADHAAR',
    id_document_number: '',
    bank_account_holder: '',
    bank_account_number: '',
    bank_ifsc_code: '',
    bank_name: '',
  })
  const [profilePhoto, setProfilePhoto] = useState(null)
  const [idDocumentFile, setIdDocumentFile] = useState(null)
  const [licenseDocumentFile, setLicenseDocumentFile] = useState(null)
  const [fieldErrors, setFieldErrors] = useState({})
  const [errorMessage, setErrorMessage] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)

  useEffect(() => {
    const paramRole = searchParams.get('role')
    if (paramRole && ACCOUNT_TYPES.some((t) => t.id === paramRole)) {
      setAccountType(paramRole)
    }
  }, [searchParams])

  const activeConfig =
    ACCOUNT_TYPES.find((item) => item.id === accountType) || ACCOUNT_TYPES[0]

  function handleSelectAccountType(nextType) {
    setAccountType(nextType)
    setFieldErrors({})
    setErrorMessage('')
    setSearchParams(nextType === 'customer' ? {} : { role: nextType }, { replace: true })
  }

  function handleChange(event) {
    const { name, value } = event.target
    setFormData((prev) => ({ ...prev, [name]: value }))
    setFieldErrors((prev) => ({ ...prev, [name]: '' }))
    setErrorMessage('')
  }

  function validateForm() {
    const errors = {}
    if (!formData.username.trim()) errors.username = 'Username is required.'
    if (!formData.email.trim()) errors.email = 'Email address is required.'
    if (accountType !== 'customer' && !formData.phone.trim()) {
      errors.phone = 'Mobile number is required for partner accounts.'
    }
    if (accountType === 'delivery') {
      if (!formData.first_name.trim()) errors.first_name = 'Full name is required.'
      if (!formData.residential_address.trim()) {
        errors.residential_address = 'Residential address is required.'
      }
      if (!formData.city.trim()) errors.city = 'City is required.'
      if (formData.vehicle_type !== 'BICYCLE' && !formData.vehicle_number.trim()) {
        errors.vehicle_number = 'Vehicle registration number is required.'
      }
      if (!formData.id_document_number.trim()) {
        errors.id_document_number = 'Identity document number is required.'
      }
      if (!formData.bank_account_number.trim()) {
        errors.bank_account_number = 'Bank account number is required for payouts.'
      }
      if (!formData.bank_ifsc_code.trim()) {
        errors.bank_ifsc_code = 'IFSC code is required.'
      }
    }
    if (!formData.password) {
      errors.password = 'Password is required.'
    } else if (formData.password.length < 8) {
      errors.password = 'Password must be at least 8 characters.'
    }
    if (formData.password !== formData.confirm_password) {
      errors.confirm_password = 'Passwords do not match.'
    }
    return errors
  }

  async function handleSubmit(event) {
    event.preventDefault()

    const clientErrors = validateForm()
    if (Object.keys(clientErrors).length > 0) {
      setFieldErrors(clientErrors)
      return
    }

    setIsSubmitting(true)
    setErrorMessage('')

    try {
      let payload
      if (accountType === 'delivery') {
        payload = new FormData()
        payload.append('username', formData.username.trim())
        payload.append('email', formData.email.trim())
        payload.append('first_name', formData.first_name.trim())
        payload.append('last_name', formData.last_name.trim())
        payload.append('phone', formData.phone.trim())
        payload.append('password', formData.password)
        payload.append('confirm_password', formData.confirm_password)
        if (formData.date_of_birth) payload.append('date_of_birth', formData.date_of_birth)
        payload.append('residential_address', formData.residential_address.trim())
        payload.append('city', formData.city.trim())
        payload.append('vehicle_type', formData.vehicle_type)
        payload.append('vehicle_number', formData.vehicle_number.trim())
        payload.append('license_number', formData.license_number.trim())
        payload.append('id_document_type', formData.id_document_type)
        payload.append('id_document_number', formData.id_document_number.trim())
        payload.append(
          'bank_account_holder',
          formData.bank_account_holder.trim() ||
            `${formData.first_name} ${formData.last_name}`.trim(),
        )
        payload.append('bank_account_number', formData.bank_account_number.trim())
        payload.append('bank_ifsc_code', formData.bank_ifsc_code.trim())
        payload.append('bank_name', formData.bank_name.trim())
        if (profilePhoto) payload.append('profile_photo', profilePhoto)
        if (idDocumentFile) payload.append('id_document', idDocumentFile)
        if (licenseDocumentFile) payload.append('license_document', licenseDocumentFile)
      } else {
        payload = {
          username: formData.username.trim(),
          email: formData.email.trim(),
          first_name: formData.first_name.trim(),
          last_name: formData.last_name.trim(),
          phone: formData.phone.trim(),
          password: formData.password,
          confirm_password: formData.confirm_password,
        }
      }

      const createdUser = await register(payload, accountType)
      navigate(getDashboardPath(createdUser), { replace: true })
    } catch (error) {
      const parsed = extractApiErrors(
        error,
        'Unable to create your account. Please check the form fields.',
      )
      setErrorMessage(parsed.message)
      setFieldErrors(parsed.fieldErrors)
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <AuthLayout
      title={activeConfig.title}
      subtitle={activeConfig.subtitle}
      badge={activeConfig.badge}
      footer={
        <p>
          Already have an account? <Link to="/login">Sign in</Link>
          {accountType === 'delivery' && (
            <>
              {' '}
              &bull; <Link to="/delivery/login">Delivery Partner Sign In</Link>
            </>
          )}
        </p>
      }
    >
      <div className="role-register-tabs" role="tablist" aria-label="Account type">
        {ACCOUNT_TYPES.map((item) => (
          <button
            key={item.id}
            type="button"
            role="tab"
            aria-selected={accountType === item.id}
            className={`tab-btn ${accountType === item.id ? 'active' : ''}`}
            onClick={() => handleSelectAccountType(item.id)}
          >
            {item.label}
          </button>
        ))}
      </div>

      <form className="auth-form" onSubmit={handleSubmit} noValidate>
        {errorMessage && (
          <div className="alert alert-error" role="alert">
            {errorMessage}
          </div>
        )}

        <div className="form-row-2">
          <FormField
            id="first_name"
            name="first_name"
            label="First Name"
            value={formData.first_name}
            onChange={handleChange}
            placeholder="Jane"
            autoComplete="given-name"
            required={accountType === 'delivery'}
            error={fieldErrors.first_name}
          />
          <FormField
            id="last_name"
            name="last_name"
            label="Last Name"
            value={formData.last_name}
            onChange={handleChange}
            placeholder="Doe"
            autoComplete="family-name"
            error={fieldErrors.last_name}
          />
        </div>

        <FormField
          id="username"
          name="username"
          label="Username"
          value={formData.username}
          onChange={handleChange}
          placeholder="janedoe"
          autoComplete="username"
          required
          error={fieldErrors.username}
        />

        <div className="form-row-2">
          <FormField
            id="email"
            name="email"
            label="Email Address"
            type="email"
            value={formData.email}
            onChange={handleChange}
            placeholder="jane@example.com"
            autoComplete="email"
            required
            error={fieldErrors.email}
          />
          <FormField
            id="phone"
            name="phone"
            label="Mobile Number"
            type="tel"
            value={formData.phone}
            onChange={handleChange}
            placeholder="+91 98765 43210"
            autoComplete="tel"
            required={accountType !== 'customer'}
            error={fieldErrors.phone}
          />
        </div>

        {accountType === 'delivery' && (
          <div className="partner-extra-box">
            <strong>Personal, Vehicle, KYC &amp; Bank Details</strong>

            <div className="form-row-2">
              <FormField
                id="dp-dob"
                name="date_of_birth"
                label="Date of Birth"
                type="date"
                value={formData.date_of_birth}
                onChange={handleChange}
                error={fieldErrors.date_of_birth}
              />
              <div className="form-field">
                <label htmlFor="dp-photo">Profile Photo (JPG/PNG)</label>
                <input
                  id="dp-photo"
                  type="file"
                  accept="image/png,image/jpeg,image/webp"
                  onChange={(e) => setProfilePhoto(e.target.files?.[0] || null)}
                />
                {fieldErrors.profile_photo && (
                  <p className="field-error">{fieldErrors.profile_photo}</p>
                )}
              </div>
            </div>

            <div className="form-row-2">
              <FormField
                id="dp-address"
                name="residential_address"
                label="Residential Address"
                value={formData.residential_address}
                onChange={handleChange}
                placeholder="House No, Street, Area"
                required
                error={fieldErrors.residential_address}
              />
              <FormField
                id="dp-city"
                name="city"
                label="Operating City"
                value={formData.city}
                onChange={handleChange}
                placeholder="e.g. Bengaluru"
                required
                error={fieldErrors.city}
              />
            </div>

            <div className="form-row-2">
              <div className="form-field">
                <label htmlFor="vehicle_type">Vehicle Type</label>
                <select
                  id="vehicle_type"
                  name="vehicle_type"
                  value={formData.vehicle_type}
                  onChange={handleChange}
                >
                  <option value="BIKE">Motorcycle</option>
                  <option value="SCOOTER">Scooter</option>
                  <option value="BICYCLE">Bicycle</option>
                  <option value="CAR">Car</option>
                </select>
              </div>
              <FormField
                id="vehicle_number"
                name="vehicle_number"
                label="Vehicle Registration No."
                value={formData.vehicle_number}
                onChange={handleChange}
                placeholder="e.g. KA01AB1234"
                required={formData.vehicle_type !== 'BICYCLE'}
                error={fieldErrors.vehicle_number}
              />
            </div>

            <div className="form-row-2">
              <FormField
                id="license_number"
                name="license_number"
                label="Driving License Number"
                value={formData.license_number}
                onChange={handleChange}
                placeholder="Required for motorized vehicles"
                error={fieldErrors.license_number}
              />
              <div className="form-field">
                <label htmlFor="dp-license-doc">License Document (Image/PDF)</label>
                <input
                  id="dp-license-doc"
                  type="file"
                  accept="image/png,image/jpeg,image/webp,application/pdf"
                  onChange={(e) => setLicenseDocumentFile(e.target.files?.[0] || null)}
                />
                {fieldErrors.license_document && (
                  <p className="field-error">{fieldErrors.license_document}</p>
                )}
              </div>
            </div>

            <div className="form-row-2">
              <div className="form-field">
                <label htmlFor="dp-id-type">ID Document Type</label>
                <select
                  id="dp-id-type"
                  name="id_document_type"
                  value={formData.id_document_type}
                  onChange={handleChange}
                >
                  <option value="AADHAAR">Aadhaar Card</option>
                  <option value="PAN">PAN Card</option>
                  <option value="PASSPORT">Passport</option>
                  <option value="VOTER_ID">Voter ID</option>
                </select>
              </div>
              <FormField
                id="dp-id-number"
                name="id_document_number"
                label="ID Document Number"
                value={formData.id_document_number}
                onChange={handleChange}
                required
                error={fieldErrors.id_document_number}
              />
            </div>

            <div className="form-field">
              <label htmlFor="dp-id-doc">Upload ID Document (JPG/PNG/PDF)</label>
              <input
                id="dp-id-doc"
                type="file"
                accept="image/png,image/jpeg,image/webp,application/pdf"
                onChange={(e) => setIdDocumentFile(e.target.files?.[0] || null)}
              />
              {fieldErrors.id_document && (
                <p className="field-error">{fieldErrors.id_document}</p>
              )}
            </div>

            <div className="form-row-2">
              <FormField
                id="dp-bank-holder"
                name="bank_account_holder"
                label="Bank Account Holder"
                value={formData.bank_account_holder}
                onChange={handleChange}
                placeholder="Name as per bank"
                error={fieldErrors.bank_account_holder}
              />
              <FormField
                id="dp-bank-name"
                name="bank_name"
                label="Bank Name"
                value={formData.bank_name}
                onChange={handleChange}
                placeholder="e.g. HDFC Bank"
                error={fieldErrors.bank_name}
              />
            </div>

            <div className="form-row-2">
              <FormField
                id="dp-bank-acc"
                name="bank_account_number"
                label="Bank Account Number"
                value={formData.bank_account_number}
                onChange={handleChange}
                required
                error={fieldErrors.bank_account_number}
              />
              <FormField
                id="dp-ifsc"
                name="bank_ifsc_code"
                label="IFSC Code"
                value={formData.bank_ifsc_code}
                onChange={handleChange}
                placeholder="e.g. HDFC0001234"
                required
                error={fieldErrors.bank_ifsc_code}
              />
            </div>
          </div>
        )}

        <FormField
          id="password"
          name="password"
          label="Password"
          type="password"
          value={formData.password}
          onChange={handleChange}
          placeholder="At least 8 characters"
          autoComplete="new-password"
          required
          hint="Use a strong password with letters, numbers, or symbols."
          error={fieldErrors.password}
        />

        <FormField
          id="confirm_password"
          name="confirm_password"
          label="Confirm Password"
          type="password"
          value={formData.confirm_password}
          onChange={handleChange}
          placeholder="Re-enter your password"
          autoComplete="new-password"
          required
          error={fieldErrors.confirm_password}
        />

        <button
          type="submit"
          className="btn btn-primary btn-block"
          disabled={isSubmitting}
        >
          {isSubmitting ? 'Creating Account...' : `Submit ${activeConfig.label} Application`}
        </button>
      </form>
    </AuthLayout>
  )
}
