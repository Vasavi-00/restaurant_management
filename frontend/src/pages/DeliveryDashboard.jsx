import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { FormField } from '../components/FormField'
import { useAuth } from '../hooks/useAuth'
import { resolveMediaUrl } from '../services/api'
import { deliveryService } from '../services/deliveryService'
import { orderService } from '../services/orderService'
import { extractApiErrors } from '../utils/authStorage'

const VERIFICATION_LABELS = {
  PENDING: 'Pending Verification',
  APPROVED: 'Approved & Active',
  REJECTED: 'Application Rejected',
  DOCS_REQUESTED: 'Documents Requested',
  SUSPENDED: 'Account Suspended',
}

const SUPPORT_CATEGORIES = [
  { value: 'PICKUP_ISSUE', label: 'Restaurant Pickup Problem' },
  { value: 'CUSTOMER_UNAVAILABLE', label: 'Customer Unavailable' },
  { value: 'WRONG_ADDRESS', label: 'Incorrect Delivery Address' },
  { value: 'ACCIDENT_EMERGENCY', label: 'Accident or Emergency' },
  { value: 'EARNINGS_ISSUE', label: 'Payment & Earnings Issue' },
  { value: 'OTHER', label: 'Other Support Request' },
]

function buildGoogleMapsUrl(addressText) {
  return `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(addressText || '')}`
}

export function DeliveryDashboard() {
  const { user, refreshProfile } = useAuth()
  const displayName = user?.first_name || user?.username

  const [activeTab, setActiveTab] = useState('overview')
  const [dashboard, setDashboard] = useState(null)
  const [earningsData, setEarningsData] = useState(null)
  const [historyList, setHistoryList] = useState([])
  const [notifications, setNotifications] = useState([])
  const [supportTickets, setSupportTickets] = useState([])

  // Filters for History
  const [historyFilter, setHistoryFilter] = useState({
    status: '',
    date_from: '',
    date_to: '',
  })

  // Active delivery inputs
  const [pickupOtpInput, setPickupOtpInput] = useState('')
  const [deliveryOtpInput, setDeliveryOtpInput] = useState('')
  const [failReasonInput, setFailReasonInput] = useState('')
  const [rejectReasons, setRejectReasons] = useState({})
  const [gpsStatus, setGpsStatus] = useState('')

  // Support form
  const [ticketForm, setTicketForm] = useState({
    category: 'PICKUP_ISSUE',
    subject: '',
    description: '',
  })

  // Profile / KYC update form
  const [profileForm, setProfileForm] = useState({
    first_name: '',
    last_name: '',
    phone: '',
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
  const [photoFile, setPhotoFile] = useState(null)
  const [idDocFile, setIdDocFile] = useState(null)
  const [licenseDocFile, setLicenseDocFile] = useState(null)

  const [isLoading, setIsLoading] = useState(true)
  const [isBusy, setIsBusy] = useState(false)
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })

  const syncProfileForm = useCallback((prof) => {
    if (!prof) return
    setProfileForm({
      first_name: prof.first_name || '',
      last_name: prof.last_name || '',
      phone: prof.phone || '',
      residential_address: prof.residential_address || '',
      city: prof.city || '',
      vehicle_type: prof.vehicle_type || 'BIKE',
      vehicle_number: prof.vehicle_number || '',
      license_number: prof.license_number || '',
      id_document_type: prof.id_document_type || 'AADHAAR',
      id_document_number: prof.id_document_number || '',
      bank_account_holder: prof.bank_account_holder || '',
      bank_account_number: prof.bank_account_number || '',
      bank_ifsc_code: prof.bank_ifsc_code || '',
      bank_name: prof.bank_name || '',
    })
  }, [])

  const loadAll = useCallback(async () => {
    setIsLoading(true)
    try {
      const [dashData, notifList, ticketList] = await Promise.all([
        deliveryService.getDashboard(),
        orderService.listNotifications(),
        deliveryService.listSupportTickets(),
      ])
      setDashboard(dashData)
      syncProfileForm(dashData.profile)
      setNotifications(notifList)
      setSupportTickets(ticketList)

      if (dashData.profile?.verification_status === 'APPROVED') {
        const [earn, hist] = await Promise.all([
          deliveryService.getEarnings(),
          deliveryService.listAssignments({ scope: 'history', ...historyFilter }),
        ])
        setEarningsData(earn)
        setHistoryList(hist)
      }
    } catch (error) {
      const parsed = extractApiErrors(error, 'Failed to load delivery partner portal.')
      setStatusMsg({ type: 'error', text: parsed.message })
    } finally {
      setIsLoading(false)
    }
  }, [syncProfileForm, historyFilter])

  useEffect(() => {
    loadAll()
  }, [loadAll])

  async function handleToggleOnline() {
    if (!dashboard?.profile) return
    setIsBusy(true)
    setStatusMsg({ type: '', text: '' })
    try {
      const updatedProfile = await deliveryService.toggleAvailability(
        !dashboard.profile.is_online,
      )
      setDashboard((prev) => ({ ...prev, profile: updatedProfile }))
      await refreshProfile()
      setStatusMsg({
        type: 'success',
        text: updatedProfile.is_online
          ? 'You are now ONLINE and eligible to receive delivery assignments.'
          : 'You are now OFFLINE.',
      })
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not change availability.')
      setStatusMsg({ type: 'error', text: parsed.message })
    } finally {
      setIsBusy(false)
    }
  }

  async function handleRespondAssignment(assignmentId, action) {
    setIsBusy(true)
    setStatusMsg({ type: '', text: '' })
    try {
      const reason = rejectReasons[assignmentId] || ''
      await deliveryService.respondAssignment(assignmentId, action, reason)
      setStatusMsg({
        type: 'success',
        text:
          action === 'ACCEPT'
            ? 'Assignment accepted! Follow the 5-stage active delivery workflow below.'
            : 'Assignment rejected and returned for reassignment.',
      })
      await loadAll()
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not respond to assignment.')
      setStatusMsg({ type: 'error', text: parsed.message })
    } finally {
      setIsBusy(false)
    }
  }

  async function handleStageAdvance(assignmentId, stage, extra = {}) {
    setIsBusy(true)
    setStatusMsg({ type: '', text: '' })
    try {
      await deliveryService.advanceStage(assignmentId, { stage, ...extra })
      setPickupOtpInput('')
      setDeliveryOtpInput('')
      setFailReasonInput('')
      setStatusMsg({
        type: 'success',
        text: `Delivery updated to ${stage.replaceAll('_', ' ')}.`,
      })
      await loadAll()
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not advance delivery stage.')
      setStatusMsg({ type: 'error', text: parsed.message })
    } finally {
      setIsBusy(false)
    }
  }

  function handleShareBrowserGps(assignmentId) {
    if (!navigator.geolocation) {
      setGpsStatus('Geolocation is not supported by your browser.')
      return
    }
    setGpsStatus('Requesting GPS permission...')
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        try {
          const lat = pos.coords.latitude.toFixed(6)
          const lng = pos.coords.longitude.toFixed(6)
          await deliveryService.updateLocation(assignmentId, lat, lng)
          setGpsStatus(`Live location shared (${lat}, ${lng}).`)
        } catch (error) {
          const parsed = extractApiErrors(error, 'Failed to send GPS location.')
          setGpsStatus(parsed.message)
        }
      },
      (err) => {
        setGpsStatus(`GPS unavailable: ${err.message}`)
      },
      { enableHighAccuracy: true, timeout: 10000 },
    )
  }

  async function handleSaveProfile(event) {
    event.preventDefault()
    setIsBusy(true)
    setStatusMsg({ type: '', text: '' })
    try {
      const fd = new FormData()
      Object.entries(profileForm).forEach(([k, v]) => {
        fd.append(k, v ?? '')
      })
      if (photoFile) fd.append('profile_photo', photoFile)
      if (idDocFile) fd.append('id_document', idDocFile)
      if (licenseDocFile) fd.append('license_document', licenseDocFile)

      const updated = await deliveryService.updateProfile(fd)
      setDashboard((prev) => ({ ...prev, profile: updated }))
      syncProfileForm(updated)
      setPhotoFile(null)
      setIdDocFile(null)
      setLicenseDocFile(null)
      await refreshProfile()
      setStatusMsg({
        type: 'success',
        text:
          updated.verification_status === 'PENDING'
            ? 'Profile & documents saved. Application is pending admin verification.'
            : 'Delivery partner profile saved.',
      })
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not update profile.')
      setStatusMsg({ type: 'error', text: parsed.message })
    } finally {
      setIsBusy(false)
    }
  }

  async function handleCreateTicket(event) {
    event.preventDefault()
    setIsBusy(true)
    setStatusMsg({ type: '', text: '' })
    try {
      const created = await deliveryService.createSupportTicket({
        ...ticketForm,
        assignment: dashboard?.active_delivery?.id || null,
      })
      setSupportTickets((prev) => [created, ...prev])
      setTicketForm({ category: 'PICKUP_ISSUE', subject: '', description: '' })
      setStatusMsg({ type: 'success', text: 'Support ticket submitted.' })
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not submit support ticket.')
      setStatusMsg({ type: 'error', text: parsed.message })
    } finally {
      setIsBusy(false)
    }
  }

  if (isLoading && !dashboard) {
    return (
      <div className="page-loader">
        <div className="spinner" />
        <p>Loading Delivery Partner Portal...</p>
      </div>
    )
  }

  const profile = dashboard?.profile || {}
  const stats = dashboard?.stats || {}
  const pendingAssignments = dashboard?.pending_assignments || []
  const activeDelivery = dashboard?.active_delivery || null
  const isApproved = profile.verification_status === 'APPROVED'
  const unreadNotifs = notifications.filter((n) => !n.is_read).length

  return (
    <div className="dashboard-page">
      <div className="page-header">
        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          {profile.profile_photo && (
            <img
              src={resolveMediaUrl(profile.profile_photo)}
              alt={displayName}
              className="restaurant-logo-img"
              style={{ width: '64px', height: '64px', borderRadius: '50%' }}
            />
          )}
          <div>
            <span className="role-badge" data-role="DELIVERY">
              Delivery Partner Portal
            </span>
            <h1>Welcome, {displayName}</h1>
            <p>
              Status:{' '}
              <strong>
                {VERIFICATION_LABELS[profile.verification_status] ||
                  profile.verification_status}
              </strong>
              {profile.city ? ` • ${profile.city}` : ''}
            </p>
          </div>
        </div>

        <div className="hero-actions">
          {isApproved && (
            <button
              type="button"
              className={`btn ${profile.is_online ? 'btn-outline' : 'btn-primary'}`}
              onClick={handleToggleOnline}
              disabled={isBusy}
            >
              {profile.is_online ? '● Online (Go Offline)' : '○ Offline (Go Online)'}
            </button>
          )}
          <Link to="/profile" className="btn btn-outline btn-sm">
            Password &amp; Security
          </Link>
        </div>
      </div>

      {statusMsg.text && (
        <div
          className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
          role="alert"
        >
          {statusMsg.text}
        </div>
      )}

      {!isApproved ? (
        <div className="menu-workspace-stack">
          <section className="panel-card">
            <span className="eyebrow">Application Verification</span>
            <h2>
              Verification Status:{' '}
              {VERIFICATION_LABELS[profile.verification_status] ||
                profile.verification_status}
            </h2>
            <p className="panel-subtitle">
              {profile.verification_status === 'PENDING' &&
                'Your delivery partner application is under review by Platform Admin. Once approved, you can go online and accept deliveries.'}
              {profile.verification_status === 'DOCS_REQUESTED' &&
                'Platform Admin has requested updated or additional verification documents below.'}
              {profile.verification_status === 'REJECTED' &&
                'Your application was rejected. Review the admin notes below and submit corrected documents.'}
              {profile.verification_status === 'SUSPENDED' &&
                'Your delivery partner account is currently suspended. Contact Platform Support for assistance.'}
            </p>
            {profile.verification_notes && (
              <div className="alert alert-error" style={{ marginTop: '0.75rem' }}>
                <strong>Admin Review Note:</strong> {profile.verification_notes}
              </div>
            )}
          </section>

          <section className="panel-card" style={{ maxWidth: '820px' }}>
            <h2>Submit or Update Verification Documents</h2>
            <p className="panel-subtitle">
              Ensure your ID, vehicle, driving license, and bank details are accurate.
            </p>

            <form className="auth-form" onSubmit={handleSaveProfile}>
              <div className="form-row-2">
                <FormField
                  id="kyc-addr"
                  name="residential_address"
                  label="Residential Address"
                  value={profileForm.residential_address}
                  onChange={(e) =>
                    setProfileForm((p) => ({ ...p, residential_address: e.target.value }))
                  }
                />
                <FormField
                  id="kyc-city"
                  name="city"
                  label="Operating City"
                  value={profileForm.city}
                  onChange={(e) =>
                    setProfileForm((p) => ({ ...p, city: e.target.value }))
                  }
                />
              </div>

              <div className="form-row-2">
                <FormField
                  id="kyc-vehicle-no"
                  name="vehicle_number"
                  label="Vehicle Number"
                  value={profileForm.vehicle_number}
                  onChange={(e) =>
                    setProfileForm((p) => ({ ...p, vehicle_number: e.target.value }))
                  }
                />
                <FormField
                  id="kyc-license-no"
                  name="license_number"
                  label="Driving License Number"
                  value={profileForm.license_number}
                  onChange={(e) =>
                    setProfileForm((p) => ({ ...p, license_number: e.target.value }))
                  }
                />
              </div>

              <div className="form-row-2">
                <div className="form-field">
                  <label htmlFor="kyc-id-upload">Upload ID Document (JPG/PNG/PDF)</label>
                  <input
                    id="kyc-id-upload"
                    type="file"
                    accept="image/png,image/jpeg,image/webp,application/pdf"
                    onChange={(e) => setIdDocFile(e.target.files?.[0] || null)}
                  />
                </div>
                <div className="form-field">
                  <label htmlFor="kyc-lic-upload">Upload Driving License (JPG/PNG/PDF)</label>
                  <input
                    id="kyc-lic-upload"
                    type="file"
                    accept="image/png,image/jpeg,image/webp,application/pdf"
                    onChange={(e) => setLicenseDocFile(e.target.files?.[0] || null)}
                  />
                </div>
              </div>

              <div className="form-row-2">
                <FormField
                  id="kyc-bank-acc"
                  name="bank_account_number"
                  label="Bank Account Number"
                  value={profileForm.bank_account_number}
                  onChange={(e) =>
                    setProfileForm((p) => ({ ...p, bank_account_number: e.target.value }))
                  }
                />
                <FormField
                  id="kyc-ifsc"
                  name="bank_ifsc_code"
                  label="IFSC Code"
                  value={profileForm.bank_ifsc_code}
                  onChange={(e) =>
                    setProfileForm((p) => ({ ...p, bank_ifsc_code: e.target.value }))
                  }
                />
              </div>

              <button type="submit" className="btn btn-primary" disabled={isBusy}>
                {isBusy ? 'Uploading...' : 'Update Verification Details'}
              </button>
            </form>
          </section>
        </div>
      ) : (
        <>
          <div className="tab-switcher" role="tablist" aria-label="Delivery Portal Sections">
            <button
              type="button"
              className={`tab-btn ${activeTab === 'overview' ? 'active' : ''}`}
              onClick={() => setActiveTab('overview')}
            >
              Dashboard &amp; Active Task
            </button>
            <button
              type="button"
              className={`tab-btn ${activeTab === 'earnings' ? 'active' : ''}`}
              onClick={() => setActiveTab('earnings')}
            >
              Earnings
            </button>
            <button
              type="button"
              className={`tab-btn ${activeTab === 'history' ? 'active' : ''}`}
              onClick={() => setActiveTab('history')}
            >
              Delivery History
            </button>
            <button
              type="button"
              className={`tab-btn ${activeTab === 'profile' ? 'active' : ''}`}
              onClick={() => setActiveTab('profile')}
            >
              KYC &amp; Bank Profile
            </button>
            <button
              type="button"
              className={`tab-btn ${activeTab === 'support' ? 'active' : ''}`}
              onClick={() => setActiveTab('support')}
            >
              Support ({supportTickets.length})
            </button>
            <button
              type="button"
              className={`tab-btn ${activeTab === 'notifications' ? 'active' : ''}`}
              onClick={() => setActiveTab('notifications')}
            >
              Alerts {unreadNotifs > 0 ? `(${unreadNotifs})` : ''}
            </button>
          </div>

          {activeTab === 'overview' && (
            <div className="menu-workspace-stack">
              <div className="stats-cards-row">
                <div className="panel-card mini-stat-card">
                  <span className="stat-label">Availability</span>
                  <strong className={profile.is_online ? 'text-success' : ''}>
                    {profile.is_online ? 'Online' : 'Offline'}
                  </strong>
                </div>
                <div className="panel-card mini-stat-card">
                  <span className="stat-label">Today&apos;s Deliveries</span>
                  <strong>{stats.today_completed_deliveries ?? 0}</strong>
                  <small>₹{stats.today_earnings ?? '0.00'} earned today</small>
                </div>
                <div className="panel-card mini-stat-card">
                  <span className="stat-label">Weekly Earnings</span>
                  <strong>₹{stats.weekly_earnings ?? '0.00'}</strong>
                  <small>{stats.total_completed_deliveries ?? 0} total completed</small>
                </div>
                <div className="panel-card mini-stat-card">
                  <span className="stat-label">Pending Requests</span>
                  <strong>{stats.pending_assignments_count ?? 0}</strong>
                </div>
              </div>

              {pendingAssignments.length > 0 && (
                <section className="panel-card">
                  <h2>New Delivery Assignment Requests ({pendingAssignments.length})</h2>
                  <p className="panel-subtitle">
                    Accept or reject within the response window.
                  </p>
                  <div className="saved-address-list" style={{ marginTop: '0.85rem' }}>
                    {pendingAssignments.map((req) => (
                      <div key={req.id} className="saved-address-card selected">
                        <div className="panel-title-row">
                          <div>
                            <strong>
                              {req.order_number} &bull; {req.restaurant_name}
                            </strong>
                            <p className="table-subtext">
                              Pickup: {req.restaurant_address}
                            </p>
                            <p className="saved-address-text">
                              Drop Area: {req.customer_delivery_info?.area},{' '}
                              {req.customer_delivery_info?.city} &bull; Est. Earning:{' '}
                              <strong>₹{req.total_earning}</strong>
                            </p>
                            {req.expires_at && (
                              <small className="table-subtext">
                                Respond before {new Date(req.expires_at).toLocaleTimeString()}
                              </small>
                            )}
                          </div>
                          <span className="role-badge">
                            {req.payment_method} &bull; ₹{req.order_total}
                          </span>
                        </div>

                        <div className="saved-address-actions" style={{ marginTop: '0.6rem' }}>
                          <button
                            type="button"
                            className="btn btn-primary btn-sm"
                            disabled={isBusy}
                            onClick={() => handleRespondAssignment(req.id, 'ACCEPT')}
                          >
                            Accept Delivery
                          </button>
                          <input
                            type="text"
                            className="inline-table-input"
                            style={{ maxWidth: '240px' }}
                            placeholder="Rejection reason..."
                            value={rejectReasons[req.id] || ''}
                            onChange={(e) =>
                              setRejectReasons((prev) => ({
                                ...prev,
                                [req.id]: e.target.value,
                              }))
                            }
                          />
                          <button
                            type="button"
                            className="btn btn-outline btn-sm"
                            disabled={isBusy}
                            onClick={() => handleRespondAssignment(req.id, 'REJECT')}
                          >
                            Reject
                          </button>
                        </div>
                      </div>
                    ))}
                  </div>
                </section>
              )}

              {activeDelivery ? (
                <section className="panel-card">
                  <div className="panel-title-row">
                    <div>
                      <span className="eyebrow">Active Delivery</span>
                      <h2>
                        {activeDelivery.order_number} &bull;{' '}
                        {activeDelivery.restaurant_name}
                      </h2>
                      <p className="panel-subtitle">
                        Stage: <strong>{activeDelivery.status.replaceAll('_', ' ')}</strong>{' '}
                        &bull; Earning: <strong>₹{activeDelivery.total_earning}</strong>
                      </p>
                    </div>
                    <button
                      type="button"
                      className="btn btn-outline btn-sm"
                      onClick={() => handleShareBrowserGps(activeDelivery.id)}
                    >
                      Share Real GPS Location
                    </button>
                  </div>

                  {gpsStatus && <p className="table-subtext">{gpsStatus}</p>}

                  <div className="two-column-grid" style={{ marginTop: '1rem' }}>
                    <div className="saved-address-card">
                      <h3>Pickup (Restaurant)</h3>
                      <p className="saved-address-name">{activeDelivery.restaurant_name}</p>
                      <p className="saved-address-text">{activeDelivery.restaurant_address}</p>
                      <p className="table-subtext">
                        Phone: {activeDelivery.restaurant_phone}
                      </p>
                      <p className="table-subtext">
                        Items:{' '}
                        {activeDelivery.items_summary
                          .map((i) => `${i.quantity}× ${i.name}`)
                          .join(', ')}
                      </p>
                      <a
                        href={buildGoogleMapsUrl(activeDelivery.restaurant_address)}
                        target="_blank"
                        rel="noreferrer"
                        className="btn btn-outline btn-sm"
                        style={{ alignSelf: 'flex-start', marginTop: '0.4rem' }}
                      >
                        Navigate to Restaurant &rarr;
                      </a>
                    </div>

                    <div className="saved-address-card">
                      <h3>Drop-off (Customer)</h3>
                      <p className="saved-address-name">
                        {activeDelivery.customer_delivery_info?.recipient_name} &bull;{' '}
                        {activeDelivery.customer_delivery_info?.phone}
                      </p>
                      <p className="saved-address-text">
                        {activeDelivery.customer_delivery_info?.formatted_address}
                      </p>
                      {activeDelivery.delivery_instructions && (
                        <p className="table-subtext">
                          Instructions: {activeDelivery.delivery_instructions}
                        </p>
                      )}
                      <p className="table-subtext">
                        Collect: <strong>₹{activeDelivery.order_total}</strong> (
                        {activeDelivery.payment_method} &bull; {activeDelivery.payment_status})
                      </p>
                      <a
                        href={buildGoogleMapsUrl(
                          activeDelivery.customer_delivery_info?.formatted_address,
                        )}
                        target="_blank"
                        rel="noreferrer"
                        className="btn btn-outline btn-sm"
                        style={{ alignSelf: 'flex-start', marginTop: '0.4rem' }}
                      >
                        Navigate to Customer &rarr;
                      </a>
                    </div>
                  </div>

                  <div className="delivery-stage-actions">
                    {activeDelivery.status === 'ACCEPTED' && (
                      <button
                        type="button"
                        className="btn btn-primary"
                        disabled={isBusy}
                        onClick={() =>
                          handleStageAdvance(activeDelivery.id, 'ARRIVED_AT_RESTAURANT')
                        }
                      >
                        Stage 2: Confirm Arrival at Restaurant
                      </button>
                    )}

                    {(activeDelivery.status === 'ACCEPTED' ||
                      activeDelivery.status === 'ARRIVED_AT_RESTAURANT') && (
                      <div className="otp-action-row">
                        <input
                          type="text"
                          value={pickupOtpInput}
                          onChange={(e) => setPickupOtpInput(e.target.value)}
                          placeholder="Enter 4-digit Restaurant Pickup OTP"
                          maxLength={6}
                        />
                        <button
                          type="button"
                          className="btn btn-primary"
                          disabled={isBusy}
                          onClick={() =>
                            handleStageAdvance(activeDelivery.id, 'PICKED_UP', {
                              otp: pickupOtpInput,
                            })
                          }
                        >
                          Stage 3: Confirm Pickup (OTP)
                        </button>
                      </div>
                    )}

                    {activeDelivery.status === 'PICKED_UP' && (
                      <button
                        type="button"
                        className="btn btn-primary"
                        disabled={isBusy}
                        onClick={() =>
                          handleStageAdvance(activeDelivery.id, 'OUT_FOR_DELIVERY')
                        }
                      >
                        Stage 4: Start Navigation / Out for Delivery
                      </button>
                    )}

                    {(activeDelivery.status === 'PICKED_UP' ||
                      activeDelivery.status === 'OUT_FOR_DELIVERY') && (
                      <div className="otp-action-row">
                        <input
                          type="text"
                          value={deliveryOtpInput}
                          onChange={(e) => setDeliveryOtpInput(e.target.value)}
                          placeholder="Enter 4-digit Customer Delivery OTP"
                          maxLength={6}
                        />
                        <button
                          type="button"
                          className="btn btn-primary"
                          disabled={isBusy}
                          onClick={() =>
                            handleStageAdvance(activeDelivery.id, 'DELIVERED', {
                              otp: deliveryOtpInput,
                            })
                          }
                        >
                          Stage 5: Confirm Delivery (OTP)
                        </button>
                      </div>
                    )}

                    <div className="otp-action-row" style={{ marginTop: '0.5rem' }}>
                      <input
                        type="text"
                        value={failReasonInput}
                        onChange={(e) => setFailReasonInput(e.target.value)}
                        placeholder="Delivery failure reason (only if undeliverable)"
                      />
                      <button
                        type="button"
                        className="btn btn-outline btn-sm"
                        disabled={isBusy}
                        onClick={() =>
                          handleStageAdvance(activeDelivery.id, 'FAILED', {
                            reason: failReasonInput,
                          })
                        }
                      >
                        Report Failed Delivery
                      </button>
                    </div>
                  </div>
                </section>
              ) : (
                pendingAssignments.length === 0 && (
                  <section className="panel-card empty-state-card">
                    <h3>No active deliveries right now</h3>
                    <p className="muted-text">
                      {profile.is_online
                        ? 'You are online and ready. New delivery assignments will appear here as soon as they are dispatched.'
                        : 'You are currently offline. Click "Go Online" above to start receiving delivery tasks.'}
                    </p>
                  </section>
                )
              )}
            </div>
          )}

          {activeTab === 'earnings' && (
            <div className="menu-workspace-stack">
              <div className="stats-cards-row">
                <div className="panel-card mini-stat-card">
                  <span className="stat-label">Today</span>
                  <strong>₹{earningsData?.summary?.today_earnings ?? '0.00'}</strong>
                </div>
                <div className="panel-card mini-stat-card">
                  <span className="stat-label">This Week</span>
                  <strong>₹{earningsData?.summary?.weekly_earnings ?? '0.00'}</strong>
                </div>
                <div className="panel-card mini-stat-card">
                  <span className="stat-label">This Month</span>
                  <strong>₹{earningsData?.summary?.monthly_earnings ?? '0.00'}</strong>
                </div>
                <div className="panel-card mini-stat-card">
                  <span className="stat-label">Pending Settlement</span>
                  <strong>₹{earningsData?.summary?.pending_amount ?? '0.00'}</strong>
                </div>
                <div className="panel-card mini-stat-card">
                  <span className="stat-label">Settled Total</span>
                  <strong className="text-success">
                    ₹{earningsData?.summary?.settled_amount ?? '0.00'}
                  </strong>
                </div>
              </div>

              <section className="panel-card">
                <h2>Delivery-Wise Earnings</h2>
                <p className="panel-subtitle">
                  {earningsData?.formula_description}
                </p>
                {!earningsData?.transactions?.length ? (
                  <p className="muted-text">Complete your first delivery to see earnings here.</p>
                ) : (
                  <div className="table-scroll">
                    <table className="users-table">
                      <thead>
                        <tr>
                          <th>Order</th>
                          <th>Restaurant</th>
                          <th>Base Fee</th>
                          <th>Incentive</th>
                          <th>Deduction</th>
                          <th>Total</th>
                          <th>Settlement</th>
                        </tr>
                      </thead>
                      <tbody>
                        {earningsData.transactions.map((tx) => (
                          <tr key={tx.id}>
                            <td>
                              <strong>{tx.order_number}</strong>
                              <div className="table-subtext">
                                {tx.delivered_at
                                  ? new Date(tx.delivered_at).toLocaleString()
                                  : ''}
                              </div>
                            </td>
                            <td>{tx.restaurant_name}</td>
                            <td>₹{tx.delivery_fee_earning}</td>
                            <td>₹{tx.incentive_amount}</td>
                            <td>₹{tx.deduction_amount}</td>
                            <td>
                              <strong>₹{tx.total_earning}</strong>
                            </td>
                            <td>
                              <span
                                className={`status-pill ${tx.settlement_status === 'SETTLED' ? 'active' : 'inactive'}`}
                              >
                                {tx.settlement_status}
                              </span>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </section>
            </div>
          )}

          {activeTab === 'history' && (
            <section className="panel-card">
              <div className="panel-title-row">
                <div>
                  <h2>Delivery History ({historyList.length})</h2>
                  <p className="panel-subtitle">
                    Completed, rejected, expired, or failed assignments.
                  </p>
                </div>
                <div className="filter-controls">
                  <select
                    value={historyFilter.status}
                    onChange={(e) =>
                      setHistoryFilter((p) => ({ ...p, status: e.target.value }))
                    }
                  >
                    <option value="">All Statuses</option>
                    <option value="DELIVERED">Delivered</option>
                    <option value="REJECTED">Rejected</option>
                    <option value="EXPIRED">Expired</option>
                    <option value="FAILED">Failed</option>
                  </select>
                  <input
                    type="date"
                    value={historyFilter.date_from}
                    onChange={(e) =>
                      setHistoryFilter((p) => ({ ...p, date_from: e.target.value }))
                    }
                  />
                  <input
                    type="date"
                    value={historyFilter.date_to}
                    onChange={(e) =>
                      setHistoryFilter((p) => ({ ...p, date_to: e.target.value }))
                    }
                  />
                </div>
              </div>

              {historyList.length === 0 ? (
                <p className="muted-text" style={{ marginTop: '1rem' }}>
                  No historical delivery records match this filter.
                </p>
              ) : (
                <div className="table-scroll" style={{ marginTop: '1rem' }}>
                  <table className="users-table">
                    <thead>
                      <tr>
                        <th>Order</th>
                        <th>Restaurant &amp; Drop Area</th>
                        <th>Status</th>
                        <th>Earning</th>
                        <th>Timestamp</th>
                      </tr>
                    </thead>
                    <tbody>
                      {historyList.map((item) => (
                        <tr key={item.id}>
                          <td>
                            <strong>{item.order_number}</strong>
                          </td>
                          <td>
                            {item.restaurant_name}
                            <div className="table-subtext">
                              {item.customer_delivery_info?.area},{' '}
                              {item.customer_delivery_info?.city}
                            </div>
                          </td>
                          <td>
                            <span
                              className={`status-pill ${item.status === 'DELIVERED' ? 'active' : 'inactive'}`}
                            >
                              {item.status.replaceAll('_', ' ')}
                            </span>
                          </td>
                          <td>
                            {item.status === 'DELIVERED' ? `₹${item.total_earning}` : '—'}
                          </td>
                          <td>
                            {new Date(
                              item.delivered_at || item.assigned_at,
                            ).toLocaleString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          )}

          {activeTab === 'profile' && (
            <section className="panel-card" style={{ maxWidth: '820px' }}>
              <h2>Partner Profile, KYC &amp; Bank Details</h2>
              <p className="panel-subtitle">
                Note: Modifying sensitive license, ID, or bank account fields triggers
                re-verification by Platform Admin.
              </p>

              <form className="auth-form" onSubmit={handleSaveProfile}>
                <div className="form-row-2">
                  <FormField
                    id="prof-fname"
                    name="first_name"
                    label="First Name"
                    value={profileForm.first_name}
                    onChange={(e) =>
                      setProfileForm((p) => ({ ...p, first_name: e.target.value }))
                    }
                  />
                  <FormField
                    id="prof-lname"
                    name="last_name"
                    label="Last Name"
                    value={profileForm.last_name}
                    onChange={(e) =>
                      setProfileForm((p) => ({ ...p, last_name: e.target.value }))
                    }
                  />
                </div>

                <div className="form-row-2">
                  <FormField
                    id="prof-phone"
                    name="phone"
                    label="Mobile Number"
                    value={profileForm.phone}
                    onChange={(e) =>
                      setProfileForm((p) => ({ ...p, phone: e.target.value }))
                    }
                  />
                  <FormField
                    id="prof-city"
                    name="city"
                    label="Operating City"
                    value={profileForm.city}
                    onChange={(e) =>
                      setProfileForm((p) => ({ ...p, city: e.target.value }))
                    }
                  />
                </div>

                <FormField
                  id="prof-address"
                  name="residential_address"
                  label="Residential Address"
                  value={profileForm.residential_address}
                  onChange={(e) =>
                    setProfileForm((p) => ({ ...p, residential_address: e.target.value }))
                  }
                />

                <div className="form-row-2">
                  <div className="form-field">
                    <label htmlFor="prof-vtype">Vehicle Type</label>
                    <select
                      id="prof-vtype"
                      value={profileForm.vehicle_type}
                      onChange={(e) =>
                        setProfileForm((p) => ({ ...p, vehicle_type: e.target.value }))
                      }
                    >
                      <option value="BIKE">Motorcycle</option>
                      <option value="SCOOTER">Scooter</option>
                      <option value="BICYCLE">Bicycle</option>
                      <option value="CAR">Car</option>
                    </select>
                  </div>
                  <FormField
                    id="prof-vnum"
                    name="vehicle_number"
                    label="Vehicle Number"
                    value={profileForm.vehicle_number}
                    onChange={(e) =>
                      setProfileForm((p) => ({ ...p, vehicle_number: e.target.value }))
                    }
                  />
                </div>

                <div className="form-row-2">
                  <FormField
                    id="prof-lic"
                    name="license_number"
                    label="Driving License Number"
                    value={profileForm.license_number}
                    onChange={(e) =>
                      setProfileForm((p) => ({ ...p, license_number: e.target.value }))
                    }
                  />
                  <FormField
                    id="prof-id-num"
                    name="id_document_number"
                    label="ID Document Number"
                    value={profileForm.id_document_number}
                    onChange={(e) =>
                      setProfileForm((p) => ({ ...p, id_document_number: e.target.value }))
                    }
                  />
                </div>

                <div className="form-row-2">
                  <FormField
                    id="prof-bank-holder"
                    name="bank_account_holder"
                    label="Bank Account Holder"
                    value={profileForm.bank_account_holder}
                    onChange={(e) =>
                      setProfileForm((p) => ({ ...p, bank_account_holder: e.target.value }))
                    }
                  />
                  <FormField
                    id="prof-bank-name"
                    name="bank_name"
                    label="Bank Name"
                    value={profileForm.bank_name}
                    onChange={(e) =>
                      setProfileForm((p) => ({ ...p, bank_name: e.target.value }))
                    }
                  />
                </div>

                <div className="form-row-2">
                  <FormField
                    id="prof-bank-acc"
                    name="bank_account_number"
                    label="Bank Account Number"
                    value={profileForm.bank_account_number}
                    onChange={(e) =>
                      setProfileForm((p) => ({ ...p, bank_account_number: e.target.value }))
                    }
                  />
                  <FormField
                    id="prof-ifsc"
                    name="bank_ifsc_code"
                    label="IFSC Code"
                    value={profileForm.bank_ifsc_code}
                    onChange={(e) =>
                      setProfileForm((p) => ({ ...p, bank_ifsc_code: e.target.value }))
                    }
                  />
                </div>

                <div className="form-row-2">
                  <div className="form-field">
                    <label htmlFor="prof-photo-up">Update Profile Photo</label>
                    <input
                      id="prof-photo-up"
                      type="file"
                      accept="image/png,image/jpeg,image/webp"
                      onChange={(e) => setPhotoFile(e.target.files?.[0] || null)}
                    />
                  </div>
                  <div className="form-field">
                    <label htmlFor="prof-id-up">Update ID Document</label>
                    <input
                      id="prof-id-up"
                      type="file"
                      accept="image/png,image/jpeg,image/webp,application/pdf"
                      onChange={(e) => setIdDocFile(e.target.files?.[0] || null)}
                    />
                  </div>
                </div>

                <button type="submit" className="btn btn-primary" disabled={isBusy}>
                  {isBusy ? 'Saving...' : 'Save Partner Profile'}
                </button>
              </form>
            </section>
          )}

          {activeTab === 'support' && (
            <div className="admin-grid">
              <section className="panel-card">
                <h2>Report an Issue</h2>
                <p className="panel-subtitle">
                  Report restaurant pickup delays, wrong addresses, emergencies, or earnings queries.
                </p>
                <form className="auth-form" onSubmit={handleCreateTicket}>
                  <div className="form-field">
                    <label htmlFor="sup-cat">Issue Category</label>
                    <select
                      id="sup-cat"
                      value={ticketForm.category}
                      onChange={(e) =>
                        setTicketForm((p) => ({ ...p, category: e.target.value }))
                      }
                    >
                      {SUPPORT_CATEGORIES.map((c) => (
                        <option key={c.value} value={c.value}>
                          {c.label}
                        </option>
                      ))}
                    </select>
                  </div>
                  <FormField
                    id="sup-subject"
                    name="subject"
                    label="Subject"
                    value={ticketForm.subject}
                    onChange={(e) =>
                      setTicketForm((p) => ({ ...p, subject: e.target.value }))
                    }
                    required
                  />
                  <div className="form-field">
                    <label htmlFor="sup-desc">Details</label>
                    <textarea
                      id="sup-desc"
                      rows="3"
                      value={ticketForm.description}
                      onChange={(e) =>
                        setTicketForm((p) => ({ ...p, description: e.target.value }))
                      }
                      required
                    />
                  </div>
                  <button type="submit" className="btn btn-primary" disabled={isBusy}>
                    Submit Support Ticket
                  </button>
                </form>
              </section>

              <section className="panel-card">
                <h2>My Support Tickets ({supportTickets.length})</h2>
                {supportTickets.length === 0 ? (
                  <p className="muted-text">No support tickets raised yet.</p>
                ) : (
                  <div className="saved-address-list" style={{ marginTop: '0.85rem' }}>
                    {supportTickets.map((t) => (
                      <div key={t.id} className="saved-address-card">
                        <div className="panel-title-row">
                          <strong>{t.subject}</strong>
                          <span className="role-badge">{t.status}</span>
                        </div>
                        <p className="table-subtext">
                          {t.category} {t.order_number ? `• ${t.order_number}` : ''}
                        </p>
                        <p className="saved-address-text">{t.description}</p>
                        {t.admin_response && (
                          <p className="table-subtext">
                            <strong>Support Reply:</strong> {t.admin_response}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </section>
            </div>
          )}

          {activeTab === 'notifications' && (
            <section className="panel-card">
              <div className="panel-title-row">
                <h2>Notifications &amp; Announcements</h2>
                {unreadNotifs > 0 && (
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    onClick={async () => {
                      await orderService.markAllNotificationsRead()
                      setNotifications((prev) =>
                        prev.map((n) => ({ ...n, is_read: true })),
                      )
                    }}
                  >
                    Mark All Read
                  </button>
                )}
              </div>
              {notifications.length === 0 ? (
                <p className="muted-text">No notifications yet.</p>
              ) : (
                <div className="saved-address-list" style={{ marginTop: '0.85rem' }}>
                  {notifications.map((n) => (
                    <div
                      key={n.id}
                      className={`saved-address-card ${!n.is_read ? 'selected' : ''}`}
                    >
                      <strong>{n.title}</strong>
                      <p className="saved-address-text">{n.message}</p>
                      <small className="table-subtext">
                        {new Date(n.created_at).toLocaleString()}
                      </small>
                    </div>
                  ))}
                </div>
              )}
            </section>
          )}
        </>
      )}
    </div>
  )
}
