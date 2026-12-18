import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { CategoryManagerPanel } from '../components/CategoryManagerPanel'
import { CouponManagerPanel } from '../components/CouponManagerPanel'
import { FormField } from '../components/FormField'
import { ProductManagerPanel } from '../components/ProductManagerPanel'
import { AdminCommissionsPanel, AdminPaymentsPanel } from '../components/admin/AdminFinancePanels'
import {
  AdminNotificationsPanel,
  AdminReviewsPanel,
  AdminSettingsAndAuditPanel,
  AdminSupportPanel,
} from '../components/admin/AdminGovernancePanels'
import { AdminOverviewPanel } from '../components/admin/AdminOverviewPanel'
import { useAuth } from '../hooks/useAuth'
import { useLocationSelector } from '../hooks/useLocationSelector'
import { authService } from '../services/authService'
import { resolveMediaUrl } from '../services/api'
import { deliveryService } from '../services/deliveryService'
import { orderService } from '../services/orderService'
import { platformService } from '../services/platformService'
import { restaurantService } from '../services/restaurantService'
import { extractApiErrors, ROLE_LABELS, ROLES } from '../utils/authStorage'

const INITIAL_STAFF_FORM = {
  username: '',
  email: '',
  first_name: '',
  last_name: '',
  phone: '',
  role: ROLES.DELIVERY,
  admin_level: 'OPERATIONS',
  password: '',
}

const INITIAL_RESTAURANT_FORM = {
  name: '',
  tagline: '',
  description: '',
  cuisine_types: '',
  address: '',
  area: '',
  city: '',
  state: '',
  postal_code: '',
  contact_number: '',
  email: '',
  opening_time: '09:00',
  closing_time: '23:00',
  estimated_delivery_minutes: '30',
  minimum_order_amount: '150.00',
  delivery_fee: '30.00',
  average_cost_for_two: '500',
  approval_status: 'APPROVED',
  commission_percentage: '15.00',
  owner: '',
  is_open: true,
  is_active: true,
  is_delivery_available: true,
  is_featured: false,
}

export function AdminDashboard() {
  const { user: currentUser } = useAuth()
  const { loadServiceLocations } = useLocationSelector()

  const [activeTab, setActiveTab] = useState('overview')

  // Restaurants state
  const [restaurants, setRestaurants] = useState([])
  const [isLoadingRestaurants, setIsLoadingRestaurants] = useState(true)
  const [restaurantListError, setRestaurantListError] = useState('')
  const [restaurantFilter, setRestaurantFilter] = useState({ search: '', approval_status: '' })
  const [restReasonMap, setRestReasonMap] = useState({})
  const [inspectedRestaurant, setInspectedRestaurant] = useState(null)
  const [editingRestaurantId, setEditingRestaurantId] = useState(null)
  const [restaurantForm, setRestaurantForm] = useState(INITIAL_RESTAURANT_FORM)
  const [logoFile, setLogoFile] = useState(null)
  const [coverFile, setCoverFile] = useState(null)
  const [restaurantErrors, setRestaurantErrors] = useState({})
  const [restaurantStatus, setRestaurantStatus] = useState({ type: '', text: '' })
  const [isSavingRestaurant, setIsSavingRestaurant] = useState(false)

  // Users, Orders, Delivery, Finance & Governance state
  const [users, setUsers] = useState([])
  const [customerSearch, setCustomerSearch] = useState('')
  const [customerStatusFilter, setCustomerStatusFilter] = useState('ALL')
  const [inspectedCustomer, setInspectedCustomer] = useState(null)
  const [suspensionReasonMap, setSuspensionReasonMap] = useState({})
  const [deliveryApps, setDeliveryApps] = useState([])
  const [deliveryAssignments, setDeliveryAssignments] = useState([])
  const [assignmentStatusFilter, setAssignmentStatusFilter] = useState('')
  const [reviewNotesMap, setReviewNotesMap] = useState({})
  const [orders, setOrders] = useState([])
  const [orderFilters, setOrderFilters] = useState({
    search: '',
    status: '',
    payment_status: '',
    restaurant: '',
    start_date: '',
    end_date: '',
  })
  const [orderOverrideMap, setOrderOverrideMap] = useState({})
  const [payments, setPayments] = useState([])
  const [adminReport, setAdminReport] = useState(null)
  const [reportPeriod, setReportPeriod] = useState('weekly')
  const [reportDateRange, setReportDateRange] = useState({ start_date: '', end_date: '' })
  const [isExportingCsv, setIsExportingCsv] = useState(false)
  const [commissionsData, setCommissionsData] = useState(null)
  const [supportTickets, setSupportTickets] = useState([])
  const [reviewsList, setReviewsList] = useState([])
  const [recentNotifications, setRecentNotifications] = useState([])
  const [platformSettings, setPlatformSettings] = useState(null)
  const [settingHistory, setSettingHistory] = useState([])
  const [auditLogs, setAuditLogs] = useState([])
  const [isLoadingUsers, setIsLoadingUsers] = useState(true)
  const [usersError, setUsersError] = useState('')
  const [staffForm, setStaffForm] = useState(INITIAL_STAFF_FORM)
  const [staffErrors, setStaffErrors] = useState({})
  const [createStatus, setCreateStatus] = useState({ type: '', text: '' })
  const [isCreatingUser, setIsCreatingUser] = useState(false)

  const loadRestaurants = useCallback(async () => {
    setIsLoadingRestaurants(true)
    setRestaurantListError('')
    try {
      const data = await restaurantService.adminListRestaurants(restaurantFilter)
      setRestaurants(Array.isArray(data) ? data : data.results || [])
    } catch (error) {
      const parsed = extractApiErrors(error, 'Failed to load restaurants.')
      setRestaurantListError(parsed.message)
    } finally {
      setIsLoadingRestaurants(false)
    }
  }, [restaurantFilter])

  const loadUsers = useCallback(async () => {
    setIsLoadingUsers(true)
    setUsersError('')
    try {
      const data = await authService.listUsers()
      setUsers(Array.isArray(data) ? data : data.results || [])
    } catch (error) {
      const parsed = extractApiErrors(error, 'Failed to load user accounts.')
      setUsersError(parsed.message)
    } finally {
      setIsLoadingUsers(false)
    }
  }, [])

  const loadReportOnly = useCallback(async () => {
    try {
      const data = await orderService.getAdminReportsOverview({
        period: reportPeriod,
        ...reportDateRange,
      })
      setAdminReport(data)
    } catch {
      // ignore
    }
  }, [reportPeriod, reportDateRange])

  const loadOrdersAndPayments = useCallback(async () => {
    try {
      const [
        ordList,
        payList,
        dpApps,
        dpAssignments,
        reportData,
        commData,
        ticketsData,
        revsData,
        notifsData,
        settingsData,
        histData,
        auditData,
      ] = await Promise.all([
        orderService.adminListOrders(orderFilters),
        orderService.adminListPayments(),
        deliveryService.adminListApplications(),
        deliveryService.adminListAssignments(),
        orderService.getAdminReportsOverview({ period: reportPeriod, ...reportDateRange }),
        platformService.adminGetCommissions(),
        platformService.adminListTickets(),
        platformService.adminListReviews(),
        platformService.adminListNotifications(),
        platformService.adminGetSettings(),
        platformService.adminGetSettingHistory(),
        platformService.adminListAuditLogs(),
      ])
      setOrders(ordList)
      setPayments(payList)
      setDeliveryApps(dpApps)
      setDeliveryAssignments(dpAssignments)
      setAdminReport(reportData)
      setCommissionsData(commData)
      setSupportTickets(ticketsData)
      setReviewsList(revsData)
      setRecentNotifications(notifsData)
      setPlatformSettings(settingsData)
      setSettingHistory(histData)
      setAuditLogs(auditData)
    } catch {
      // ignore if partial
    }
  }, [orderFilters, reportPeriod, reportDateRange])

  useEffect(() => {
    loadRestaurants()
    loadUsers()
    loadOrdersAndPayments()
  }, [loadRestaurants, loadUsers, loadOrdersAndPayments])

  function handleRestaurantFieldChange(event) {
    const { name, value, type, checked } = event.target
    setRestaurantForm((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
    }))
    setRestaurantErrors((prev) => ({ ...prev, [name]: '' }))
    setRestaurantStatus({ type: '', text: '' })
  }

  function startEditRestaurant(item) {
    setEditingRestaurantId(item.id)
    setRestaurantForm({
      name: item.name || '',
      tagline: item.tagline || '',
      description: item.description || '',
      cuisine_types: item.cuisine_types || '',
      address: item.address || '',
      area: item.area || '',
      city: item.city || '',
      state: item.state || '',
      postal_code: item.postal_code || '',
      contact_number: item.contact_number || '',
      email: item.email || '',
      opening_time: item.opening_time ? item.opening_time.slice(0, 5) : '09:00',
      closing_time: item.closing_time ? item.closing_time.slice(0, 5) : '23:00',
      estimated_delivery_minutes: String(item.estimated_delivery_minutes ?? 30),
      minimum_order_amount: String(item.minimum_order_amount ?? '0.00'),
      delivery_fee: String(item.delivery_fee ?? '0.00'),
      average_cost_for_two: String(item.average_cost_for_two ?? 400),
      approval_status: item.approval_status || 'APPROVED',
      commission_percentage: String(item.commission_percentage ?? '15.00'),
      owner: item.owner ? String(item.owner) : '',
      is_open: Boolean(item.is_open),
      is_active: Boolean(item.is_active),
      is_delivery_available: Boolean(item.is_delivery_available),
      is_featured: Boolean(item.is_featured),
    })
    setLogoFile(null)
    setCoverFile(null)
    setRestaurantErrors({})
    setRestaurantStatus({ type: '', text: '' })
  }

  function resetRestaurantForm() {
    setEditingRestaurantId(null)
    setRestaurantForm(INITIAL_RESTAURANT_FORM)
    setLogoFile(null)
    setCoverFile(null)
    setRestaurantErrors({})
  }

  async function handleSaveRestaurant(event) {
    event.preventDefault()
    setIsSavingRestaurant(true)
    setRestaurantErrors({})
    setRestaurantStatus({ type: '', text: '' })

    try {
      const formData = new FormData()
      Object.entries(restaurantForm).forEach(([key, val]) => {
        if (key === 'owner' && !val) return
        formData.append(key, typeof val === 'boolean' ? String(val) : val)
      })
      if (logoFile) formData.append('logo', logoFile)
      if (coverFile) formData.append('cover_image', coverFile)

      if (editingRestaurantId) {
        const updated = await restaurantService.adminUpdateRestaurant(
          editingRestaurantId,
          formData,
        )
        setRestaurants((prev) =>
          prev.map((item) => (item.id === updated.id ? updated : item)),
        )
        setRestaurantStatus({
          type: 'success',
          text: `Updated "${updated.name}".`,
        })
      } else {
        const created = await restaurantService.adminCreateRestaurant(formData)
        setRestaurants((prev) => [created, ...prev])
        setRestaurantStatus({
          type: 'success',
          text: `Created restaurant "${created.name}".`,
        })
      }

      resetRestaurantForm()
      loadServiceLocations()
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not save restaurant details.')
      setRestaurantStatus({ type: 'error', text: parsed.message })
      setRestaurantErrors(parsed.fieldErrors)
    } finally {
      setIsSavingRestaurant(false)
    }
  }

  async function handleUpdateRestaurantQuick(item, patchData) {
    try {
      const updated = await restaurantService.adminUpdateRestaurant(item.id, patchData)
      setRestaurants((prev) => prev.map((r) => (r.id === updated.id ? updated : r)))
      loadServiceLocations()
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not update restaurant.')
      setRestaurantListError(parsed.message)
    }
  }

  async function handleReviewRestaurant(item, action) {
    const reason = (restReasonMap[item.id] || '').trim()
    if ((action === 'REJECTED' || action === 'DOCS_REQUESTED') && !reason) {
      setRestaurantListError('Please provide notes before rejecting or requesting documents.')
      return
    }
    setRestaurantListError('')
    try {
      const updated = await restaurantService.adminReviewRestaurant(item.id, action, reason)
      setRestaurants((prev) => prev.map((r) => (r.id === updated.id ? updated : r)))
      await loadOrdersAndPayments()
      loadServiceLocations()
    } catch (error) {
      setRestaurantListError(
        extractApiErrors(error, 'Failed to apply restaurant moderation action.').message,
      )
    }
  }

  async function handleInspectRestaurant(id) {
    try {
      const insights = await platformService.adminGetRestaurantInsights(id)
      setInspectedRestaurant(insights)
    } catch (error) {
      setRestaurantListError(
        extractApiErrors(error, 'Could not load restaurant profile insights.').message,
      )
    }
  }

  async function handleInspectCustomer(cust) {
    try {
      const detail = await platformService.adminGetCustomerDetail(cust.id)
      setInspectedCustomer(detail)
    } catch (error) {
      setUsersError(extractApiErrors(error, 'Could not load customer details.').message)
    }
  }

  async function handleOverrideOrderStatus(orderNumber) {
    const entry = orderOverrideMap[orderNumber] || {}
    if (!entry.status || !(entry.reason || '').trim()) {
      setUsersError('Select a target status and provide an administrative reason.')
      return
    }
    setUsersError('')
    try {
      await orderService.adminOverrideOrderStatus(orderNumber, entry.status, entry.reason.trim())
      setOrderOverrideMap((prev) => ({ ...prev, [orderNumber]: {} }))
      await loadOrdersAndPayments()
    } catch (error) {
      setUsersError(extractApiErrors(error, 'Order status override failed.').message)
    }
  }

  async function handleDownloadCsv(type) {
    setIsExportingCsv(true)
    try {
      await platformService.adminDownloadCsv(type, reportDateRange)
    } catch (error) {
      setUsersError(extractApiErrors(error, 'CSV export failed.').message)
    } finally {
      setIsExportingCsv(false)
    }
  }

  function handleUserFieldChange(event) {
    const { name, value } = event.target
    setStaffForm((prev) => ({ ...prev, [name]: value }))
    setStaffErrors((prev) => ({ ...prev, [name]: '' }))
    setCreateStatus({ type: '', text: '' })
  }

  async function handleCreateUser(event) {
    event.preventDefault()
    setIsCreatingUser(true)
    setCreateStatus({ type: '', text: '' })
    setStaffErrors({})

    try {
      const created = await authService.createUser({
        ...staffForm,
        username: staffForm.username.trim(),
        email: staffForm.email.trim(),
        first_name: staffForm.first_name.trim(),
        last_name: staffForm.last_name.trim(),
        phone: staffForm.phone.trim(),
      })
      setUsers((prev) => [created, ...prev])
      setStaffForm(INITIAL_STAFF_FORM)
      setCreateStatus({
        type: 'success',
        text: `Created ${ROLE_LABELS[created.role] || created.role} account for @${created.username}.`,
      })
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not create user account.')
      setCreateStatus({ type: 'error', text: parsed.message })
      setStaffErrors(parsed.fieldErrors)
    } finally {
      setIsCreatingUser(false)
    }
  }

  async function handleToggleActive(targetUser) {
    try {
      const updated = await authService.updateUser(targetUser.id, {
        is_active: !targetUser.is_active,
        suspension_reason: suspensionReasonMap[targetUser.id] || '',
      })
      setUsers((prev) => prev.map((item) => (item.id === updated.id ? updated : item)))
      await loadOrdersAndPayments()
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not update account status.')
      setUsersError(parsed.message)
    }
  }

  async function handleAssignDelivery(orderNumber, deliveryPartnerId) {
    if (!deliveryPartnerId) return
    try {
      const updated = await orderService.adminAssignDelivery(
        orderNumber,
        Number(deliveryPartnerId),
      )
      setOrders((prev) =>
        prev.map((o) => (o.order_number === orderNumber ? updated : o)),
      )
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not assign delivery partner.')
      setUsersError(parsed.message)
    }
  }

  async function handleAutoDispatch(orderNumber) {
    try {
      await deliveryService.adminAutoDispatch(orderNumber)
      await loadOrdersAndPayments()
    } catch (error) {
      const parsed = extractApiErrors(error, 'No eligible online verified partner available.')
      setUsersError(parsed.message)
    }
  }

  async function handleReviewDeliveryApp(userId, verificationStatus) {
    const notes = (reviewNotesMap[userId] || '').trim()
    if (
      (verificationStatus === 'REJECTED' || verificationStatus === 'DOCS_REQUESTED') &&
      !notes
    ) {
      setUsersError('Please enter review notes before rejecting or requesting documents.')
      return
    }
    setUsersError('')
    try {
      const updatedApp = await deliveryService.adminReviewApplication(userId, {
        verification_status: verificationStatus,
        verification_notes: notes,
      })
      setDeliveryApps((prev) =>
        prev.map((a) => (a.user_id === userId ? updatedApp : a)),
      )
      await loadUsers()
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not update delivery verification.')
      setUsersError(parsed.message)
    }
  }

  async function handleToggleDeliveryVerified(targetUser) {
    const currentlyVerified = Boolean(targetUser.delivery_profile?.is_verified)
    try {
      const updated = await authService.updateUser(targetUser.id, {
        delivery_verified: !currentlyVerified,
      })
      setUsers((prev) => prev.map((item) => (item.id === updated.id ? updated : item)))
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not update verification status.')
      setUsersError(parsed.message)
    }
  }

  const customersList = users.filter((u) => !u.is_superuser && u.role === ROLES.CUSTOMER)
  const partnerList = users.filter((u) => !u.is_superuser && u.role === ROLES.RESTAURANT)
  const deliveryList = users.filter((u) => !u.is_superuser && u.role === ROLES.DELIVERY)
  const adminUsersList = users.filter((u) => u.is_superuser || u.role === ROLES.ADMIN)
  const onlineDeliveryCount = deliveryList.filter((u) => u.delivery_profile?.is_online).length
  const pendingRestaurantsCount = restaurants.filter(
    (r) => r.approval_status === 'PENDING' || r.approval_status === 'DOCS_REQUESTED',
  ).length
  const openTicketsCount = supportTickets.filter(
    (t) => ['OPEN', 'IN_PROGRESS', 'WAITING_FOR_RESPONSE'].includes(t.status),
  ).length
  const filteredCustomers = customersList.filter((c) => {
    if (customerStatusFilter === 'ACTIVE' && !c.is_active) return false
    if (customerStatusFilter === 'SUSPENDED' && c.is_active) return false
    if (customerSearch.trim()) {
      const q = customerSearch.toLowerCase()
      return `${c.username} ${c.email} ${c.phone} ${c.first_name} ${c.last_name}`
        .toLowerCase()
        .includes(q)
    }
    return true
  })

  return (
    <div className="dashboard-page">
      <div className="page-header">
        <div>
          <span className="role-badge" data-role="ADMIN">Platform Admin Portal</span>
          <h1>Platform Control Center</h1>
          <p>
            Manage customers, restaurants, approvals, commissions, payments, support, moderation, and settings.
          </p>
        </div>

        <div className="tab-switcher" role="tablist" aria-label="Platform Admin sections">
          {[
            { id: 'overview', label: 'Overview' },
            { id: 'restaurants', label: `Restaurants (${restaurants.length})` },
            { id: 'categories', label: 'Categories' },
            { id: 'products', label: 'Products' },
            { id: 'orders', label: `Orders (${orders.length})` },
            { id: 'delivery', label: `Delivery (${deliveryList.length})` },
            { id: 'commissions', label: 'Commissions' },
            { id: 'payments', label: `Payments (${payments.length})` },
            { id: 'coupons', label: 'Coupons' },
            { id: 'support', label: `Support (${openTicketsCount})` },
            { id: 'reviews', label: `Reviews (${reviewsList.length})` },
            { id: 'notifications', label: 'Announcements' },
            { id: 'reports', label: 'Reports & CSV' },
            { id: 'customers', label: `Customers (${customersList.length})` },
            { id: 'settings', label: 'Settings & Audit' },
            { id: 'users', label: `All Users (${users.length})` },
          ].map((tab) => (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={activeTab === tab.id}
              className={`tab-btn ${activeTab === tab.id ? 'active' : ''}`}
              onClick={() => setActiveTab(tab.id)}
            >
              {tab.label}
            </button>
          ))}
        </div>
      </div>

      {activeTab !== 'overview' && activeTab !== 'reports' && (
        <div className="stats-cards-row">
          <div className="panel-card mini-stat-card">
            <span className="stat-label">Restaurants</span>
            <strong>{restaurants.length}</strong>
            <small>{pendingRestaurantsCount} pending review</small>
          </div>
          <div className="panel-card mini-stat-card">
            <span className="stat-label">Customers</span>
            <strong>{customersList.length}</strong>
            <small>{openTicketsCount} open support tickets</small>
          </div>
          <div className="panel-card mini-stat-card">
            <span className="stat-label">Delivery Partners</span>
            <strong>{deliveryList.length}</strong>
            <small>{onlineDeliveryCount} currently online</small>
          </div>
          <div className="panel-card mini-stat-card">
            <span className="stat-label">Revenue &amp; Commission</span>
            <strong>&#8377;{adminReport?.kpis?.total_sales ?? '0.00'}</strong>
            <small>Est. comm: &#8377;{adminReport?.kpis?.estimated_commission ?? '0.00'}</small>
          </div>
        </div>
      )}

      {activeTab === 'overview' && (
        <AdminOverviewPanel
          report={adminReport}
          period={reportPeriod}
          onPeriodChange={setReportPeriod}
          dateRange={reportDateRange}
          onDateRangeChange={setReportDateRange}
          onRefresh={loadReportOnly}
          isExporting={isExportingCsv}
          onDownloadCsv={handleDownloadCsv}
        />
      )}

      {activeTab === 'restaurants' && (
        <div className="admin-grid">
          <section className="panel-card">
            <div className="panel-title-row">
              <div>
                <h2>
                  {editingRestaurantId ? 'Edit Restaurant' : 'Add New Restaurant'}
                </h2>
                <p className="panel-subtitle">
                  Configure location, hours, approval status, commission %, and brand images.
                </p>
              </div>
              {editingRestaurantId && (
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  onClick={resetRestaurantForm}
                >
                  Cancel Edit
                </button>
              )}
            </div>

            <form className="auth-form" onSubmit={handleSaveRestaurant} noValidate>
              {restaurantStatus.text && (
                <div
                  className={`alert ${restaurantStatus.type === 'success' ? 'alert-success' : 'alert-error'}`}
                  role="alert"
                >
                  {restaurantStatus.text}
                </div>
              )}

              <FormField
                id="rest-name"
                name="name"
                label="Restaurant Name"
                value={restaurantForm.name}
                onChange={handleRestaurantFieldChange}
                placeholder="e.g. Saffron & Hearth"
                required
                error={restaurantErrors.name}
              />

              <FormField
                id="rest-tagline"
                name="tagline"
                label="Tagline"
                value={restaurantForm.tagline}
                onChange={handleRestaurantFieldChange}
                placeholder="e.g. Royal Awadhi & Wood-Fired Kitchen"
                error={restaurantErrors.tagline}
              />

              <FormField
                id="rest-cuisines"
                name="cuisine_types"
                label="Cuisine Types"
                value={restaurantForm.cuisine_types}
                onChange={handleRestaurantFieldChange}
                placeholder="North Indian, Biryani, Tandoor"
                required
                error={restaurantErrors.cuisine_types}
              />

              <div className="form-field">
                <label htmlFor="rest-description">Description</label>
                <textarea
                  id="rest-description"
                  name="description"
                  rows="3"
                  value={restaurantForm.description}
                  onChange={handleRestaurantFieldChange}
                  placeholder="Describe the kitchen, specialties, and dining style..."
                />
              </div>

              <FormField
                id="rest-address"
                name="address"
                label="Street Address"
                value={restaurantForm.address}
                onChange={handleRestaurantFieldChange}
                required
                error={restaurantErrors.address}
              />

              <div className="form-row-2">
                <FormField
                  id="rest-area"
                  name="area"
                  label="Area / Locality"
                  value={restaurantForm.area}
                  onChange={handleRestaurantFieldChange}
                  placeholder="Indiranagar"
                  required
                  error={restaurantErrors.area}
                />
                <FormField
                  id="rest-city"
                  name="city"
                  label="City"
                  value={restaurantForm.city}
                  onChange={handleRestaurantFieldChange}
                  placeholder="Bengaluru"
                  required
                  error={restaurantErrors.city}
                />
              </div>

              <div className="form-row-2">
                <FormField
                  id="rest-state"
                  name="state"
                  label="State"
                  value={restaurantForm.state}
                  onChange={handleRestaurantFieldChange}
                  required
                  error={restaurantErrors.state}
                />
                <FormField
                  id="rest-postal"
                  name="postal_code"
                  label="Postal Code"
                  value={restaurantForm.postal_code}
                  onChange={handleRestaurantFieldChange}
                  required
                  error={restaurantErrors.postal_code}
                />
              </div>

              <div className="form-row-2">
                <FormField
                  id="rest-phone"
                  name="contact_number"
                  label="Contact Number"
                  type="tel"
                  value={restaurantForm.contact_number}
                  onChange={handleRestaurantFieldChange}
                  required
                  error={restaurantErrors.contact_number}
                />
                <FormField
                  id="rest-email"
                  name="email"
                  label="Restaurant Email"
                  type="email"
                  value={restaurantForm.email}
                  onChange={handleRestaurantFieldChange}
                  required
                  error={restaurantErrors.email}
                />
              </div>

              <div className="form-row-2">
                <FormField
                  id="rest-open"
                  name="opening_time"
                  label="Opening Time"
                  type="time"
                  value={restaurantForm.opening_time}
                  onChange={handleRestaurantFieldChange}
                  required
                  error={restaurantErrors.opening_time}
                />
                <FormField
                  id="rest-close"
                  name="closing_time"
                  label="Closing Time"
                  type="time"
                  value={restaurantForm.closing_time}
                  onChange={handleRestaurantFieldChange}
                  required
                  error={restaurantErrors.closing_time}
                />
              </div>

              <div className="form-row-2">
                <div className="form-field">
                  <label htmlFor="rest-approval">Approval Status</label>
                  <select
                    id="rest-approval"
                    name="approval_status"
                    value={restaurantForm.approval_status}
                    onChange={handleRestaurantFieldChange}
                  >
                    <option value="APPROVED">Approved</option>
                    <option value="PENDING">Pending Approval</option>
                    <option value="SUSPENDED">Suspended</option>
                    <option value="REJECTED">Rejected</option>
                  </select>
                </div>
                <FormField
                  id="rest-commission"
                  name="commission_percentage"
                  label="Platform Commission (%)"
                  type="number"
                  value={restaurantForm.commission_percentage}
                  onChange={handleRestaurantFieldChange}
                  error={restaurantErrors.commission_percentage}
                />
              </div>

              <div className="form-field">
                <label htmlFor="rest-owner">Assign Restaurant Partner (Owner)</label>
                <select
                  id="rest-owner"
                  name="owner"
                  value={restaurantForm.owner}
                  onChange={handleRestaurantFieldChange}
                >
                  <option value="">Default (Current Admin)</option>
                  {partnerList.map((partner) => (
                    <option key={partner.id} value={partner.id}>
                      @{partner.username} ({partner.email})
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-row-2">
                <FormField
                  id="rest-min-order"
                  name="minimum_order_amount"
                  label="Min Order (₹)"
                  type="number"
                  value={restaurantForm.minimum_order_amount}
                  onChange={handleRestaurantFieldChange}
                  error={restaurantErrors.minimum_order_amount}
                />
                <FormField
                  id="rest-delivery-fee"
                  name="delivery_fee"
                  label="Delivery Fee (₹)"
                  type="number"
                  value={restaurantForm.delivery_fee}
                  onChange={handleRestaurantFieldChange}
                  error={restaurantErrors.delivery_fee}
                />
              </div>

              <div className="form-row-2">
                <FormField
                  id="rest-eta"
                  name="estimated_delivery_minutes"
                  label="Delivery ETA (mins)"
                  type="number"
                  value={restaurantForm.estimated_delivery_minutes}
                  onChange={handleRestaurantFieldChange}
                  error={restaurantErrors.estimated_delivery_minutes}
                />
                <FormField
                  id="rest-cost-two"
                  name="average_cost_for_two"
                  label="Avg Cost for Two (₹)"
                  type="number"
                  value={restaurantForm.average_cost_for_two}
                  onChange={handleRestaurantFieldChange}
                  error={restaurantErrors.average_cost_for_two}
                />
              </div>

              <div className="form-row-2">
                <div className="form-field">
                  <label htmlFor="rest-logo">Logo Image (JPG/PNG/WEBP)</label>
                  <input
                    id="rest-logo"
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    onChange={(e) => setLogoFile(e.target.files?.[0] || null)}
                  />
                  {restaurantErrors.logo && (
                    <p className="field-error">{restaurantErrors.logo}</p>
                  )}
                </div>

                <div className="form-field">
                  <label htmlFor="rest-cover">Cover Image (JPG/PNG/WEBP)</label>
                  <input
                    id="rest-cover"
                    type="file"
                    accept="image/png,image/jpeg,image/webp"
                    onChange={(e) => setCoverFile(e.target.files?.[0] || null)}
                  />
                  {restaurantErrors.cover_image && (
                    <p className="field-error">{restaurantErrors.cover_image}</p>
                  )}
                </div>
              </div>

              <div className="checkbox-grid">
                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    name="is_open"
                    checked={restaurantForm.is_open}
                    onChange={handleRestaurantFieldChange}
                  />
                  <span>Open Now</span>
                </label>
                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    name="is_active"
                    checked={restaurantForm.is_active}
                    onChange={handleRestaurantFieldChange}
                  />
                  <span>Active Listing</span>
                </label>
                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    name="is_delivery_available"
                    checked={restaurantForm.is_delivery_available}
                    onChange={handleRestaurantFieldChange}
                  />
                  <span>Delivery Available</span>
                </label>
                <label className="checkbox-row">
                  <input
                    type="checkbox"
                    name="is_featured"
                    checked={restaurantForm.is_featured}
                    onChange={handleRestaurantFieldChange}
                  />
                  <span>Featured on Home</span>
                </label>
              </div>

              <button
                type="submit"
                className="btn btn-primary"
                disabled={isSavingRestaurant}
              >
                {isSavingRestaurant
                  ? 'Saving Restaurant...'
                  : editingRestaurantId
                    ? 'Update Restaurant'
                    : 'Create Restaurant'}
              </button>
            </form>
          </section>

          <section className="panel-card">
            <div className="panel-title-row">
              <div>
                <h2>Partner Restaurants ({restaurants.length})</h2>
                <p className="panel-subtitle">
                  Verify KYC docs, approve/reject applications, suspend/reactivate, and inspect menus &amp; orders.
                </p>
              </div>
              <div className="table-actions">
                <input
                  type="text"
                  className="inline-table-input"
                  placeholder="Search restaurant / city..."
                  value={restaurantFilter.search}
                  onChange={(e) =>
                    setRestaurantFilter((p) => ({ ...p, search: e.target.value }))
                  }
                />
                <select
                  className="inline-table-input"
                  value={restaurantFilter.approval_status}
                  onChange={(e) =>
                    setRestaurantFilter((p) => ({ ...p, approval_status: e.target.value }))
                  }
                >
                  <option value="">All Statuses</option>
                  <option value="PENDING">Pending</option>
                  <option value="DOCS_REQUESTED">Docs Requested</option>
                  <option value="APPROVED">Approved</option>
                  <option value="SUSPENDED">Suspended</option>
                  <option value="REJECTED">Rejected</option>
                </select>
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  onClick={loadRestaurants}
                  disabled={isLoadingRestaurants}
                >
                  Filter
                </button>
              </div>
            </div>

            {restaurantListError && (
              <div className="alert alert-error" role="alert">
                {restaurantListError}
              </div>
            )}

            {inspectedRestaurant && (
              <div className="saved-address-card" style={{ margin: '1rem 0' }}>
                <div className="panel-title-row">
                  <div>
                    <strong>
                      Profile Insights: {inspectedRestaurant.restaurant.name}
                    </strong>
                    <div className="table-subtext">
                      Owner: @{inspectedRestaurant.restaurant.owner_username} &bull;{' '}
                      {inspectedRestaurant.restaurant.owner_email} &bull;{' '}
                      {inspectedRestaurant.restaurant.owner_phone || inspectedRestaurant.restaurant.contact_number}
                    </div>
                    <div className="table-subtext">
                      FSSAI: {inspectedRestaurant.restaurant.fssai_license_number || 'N/A'} &bull; GST:{' '}
                      {inspectedRestaurant.restaurant.gst_number || 'N/A'} &bull; Commission:{' '}
                      {inspectedRestaurant.restaurant.commission_percentage}%
                    </div>
                  </div>
                  <button
                    type="button"
                    className="btn btn-outline btn-sm"
                    onClick={() => setInspectedRestaurant(null)}
                  >
                    Close Insights
                  </button>
                </div>
                <p className="table-subtext" style={{ marginTop: '0.35rem' }}>
                  Menu items: {inspectedRestaurant.products?.length ?? 0} &bull; Recent orders:{' '}
                  {inspectedRestaurant.orders?.length ?? 0} &bull; Settlements:{' '}
                  {inspectedRestaurant.settlements?.length ?? 0}
                </p>
                {inspectedRestaurant.restaurant.verification_document && (
                  <a
                    href={resolveMediaUrl(inspectedRestaurant.restaurant.verification_document)}
                    target="_blank"
                    rel="noreferrer"
                    className="btn btn-outline btn-sm"
                    style={{ marginTop: '0.35rem' }}
                  >
                    View Verification Doc
                  </a>
                )}
              </div>
            )}

            {isLoadingRestaurants ? (
              <p className="muted-text">Loading restaurants...</p>
            ) : restaurants.length === 0 ? (
              <p className="muted-text">No restaurants match.</p>
            ) : (
              <div className="saved-address-list" style={{ marginTop: '0.75rem' }}>
                {restaurants.map((item) => (
                  <div key={item.id} className="saved-address-card">
                    <div className="panel-title-row">
                      <div>
                        <strong>{item.name}</strong>
                        <div className="table-subtext">
                          {item.area}, {item.city} &bull; {item.cuisine_types}
                        </div>
                        <div className="table-subtext">
                          Owner: @{item.owner_username || 'admin'} &bull; {item.email} &bull;{' '}
                          {item.contact_number}
                        </div>
                        <div className="table-subtext">
                          Commission: {item.commission_percentage}% &bull;{' '}
                          {item.is_open ? 'Open' : 'Closed'} &bull; Registered{' '}
                          {new Date(item.created_at).toLocaleDateString()}
                        </div>
                      </div>
                      <span
                        className={`status-pill ${item.approval_status === 'APPROVED' ? 'active' : 'inactive'}`}
                      >
                        {item.approval_status}
                      </span>
                    </div>

                    <div className="saved-address-actions" style={{ marginTop: '0.5rem' }}>
                      <input
                        type="text"
                        className="inline-table-input"
                        style={{ maxWidth: '220px' }}
                        placeholder="Review / suspension note..."
                        value={restReasonMap[item.id] ?? item.verification_notes ?? ''}
                        onChange={(e) =>
                          setRestReasonMap((p) => ({ ...p, [item.id]: e.target.value }))
                        }
                      />
                      {item.approval_status !== 'APPROVED' ? (
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          onClick={() => handleReviewRestaurant(item, 'APPROVED')}
                        >
                          Approve
                        </button>
                      ) : (
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          onClick={() => handleReviewRestaurant(item, 'SUSPENDED')}
                        >
                          Suspend
                        </button>
                      )}
                      <button
                        type="button"
                        className="btn btn-outline btn-sm"
                        onClick={() => handleReviewRestaurant(item, 'DOCS_REQUESTED')}
                      >
                        Request Docs
                      </button>
                      <button
                        type="button"
                        className="btn btn-outline btn-sm"
                        onClick={() => handleReviewRestaurant(item, 'REJECTED')}
                      >
                        Reject
                      </button>
                      <button
                        type="button"
                        className="btn btn-outline btn-sm"
                        onClick={() => handleInspectRestaurant(item.id)}
                      >
                        Inspect
                      </button>
                      <button
                        type="button"
                        className="btn btn-outline btn-sm"
                        onClick={() => startEditRestaurant(item)}
                      >
                        Edit
                      </button>
                      {item.approval_status === 'APPROVED' && (
                        <Link
                          to={`/restaurants/${item.slug}`}
                          className="btn btn-outline btn-sm"
                        >
                          Storefront
                        </Link>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        </div>
      )}

      {activeTab === 'categories' && <CategoryManagerPanel />}

      {activeTab === 'products' && (
        <ProductManagerPanel mode="admin" restaurants={restaurants} />
      )}

      {activeTab === 'orders' && (
        <section className="panel-card">
          <div className="panel-title-row">
            <div>
              <h2>Platform Orders ({orders.length})</h2>
              <p className="panel-subtitle">
                Search orders, filter by status/payment/restaurant/date, assign riders, or record audited overrides.
              </p>
            </div>
            <div className="table-actions">
              <input
                type="text"
                className="inline-table-input"
                placeholder="Order #, customer, rest..."
                value={orderFilters.search}
                onChange={(e) =>
                  setOrderFilters((p) => ({ ...p, search: e.target.value }))
                }
              />
              <select
                className="inline-table-input"
                value={orderFilters.status}
                onChange={(e) =>
                  setOrderFilters((p) => ({ ...p, status: e.target.value }))
                }
              >
                <option value="">All Order Statuses</option>
                <option value="PENDING">Pending</option>
                <option value="CONFIRMED">Confirmed</option>
                <option value="PREPARING">Preparing</option>
                <option value="READY_FOR_PICKUP">Ready for Pickup</option>
                <option value="DELIVERY_ASSIGNED">Delivery Assigned</option>
                <option value="PICKED_UP">Picked Up</option>
                <option value="OUT_FOR_DELIVERY">Out for Delivery</option>
                <option value="DELIVERED">Delivered</option>
                <option value="CANCELLED">Cancelled</option>
                <option value="REJECTED">Rejected</option>
                <option value="FAILED">Failed</option>
              </select>
              <select
                className="inline-table-input"
                value={orderFilters.payment_status}
                onChange={(e) =>
                  setOrderFilters((p) => ({ ...p, payment_status: e.target.value }))
                }
              >
                <option value="">All Payments</option>
                <option value="PAID">Paid</option>
                <option value="PENDING">Pending</option>
                <option value="FAILED">Failed</option>
                <option value="REFUNDED">Refunded</option>
              </select>
              <input
                type="date"
                className="inline-table-input"
                value={orderFilters.start_date}
                onChange={(e) =>
                  setOrderFilters((p) => ({ ...p, start_date: e.target.value }))
                }
              />
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={loadOrdersAndPayments}
              >
                Apply Filters
              </button>
            </div>
          </div>

          {usersError && (
            <div className="alert alert-error" role="alert" style={{ marginTop: '0.75rem' }}>
              {usersError}
            </div>
          )}

          {orders.length === 0 ? (
            <p className="muted-text" style={{ marginTop: '1rem' }}>No orders match the current filters.</p>
          ) : (
            <div className="table-scroll" style={{ marginTop: '0.75rem' }}>
              <table className="users-table">
                <thead>
                  <tr>
                    <th>Order</th>
                    <th>Restaurant &amp; Customer</th>
                    <th>Financials &amp; Commission</th>
                    <th>Status</th>
                    <th>Assign Rider / Admin Override</th>
                  </tr>
                </thead>
                <tbody>
                  {orders.map((order) => (
                    <tr key={order.id}>
                      <td>
                        <strong>{order.order_number}</strong>
                        <div className="table-subtext">
                          {new Date(order.created_at).toLocaleString()}
                        </div>
                        <div className="table-subtext">
                          {(order.items || []).map((i) => `${i.quantity}x ${i.product_name_snapshot}`).join(', ')}
                        </div>
                      </td>
                      <td>
                        <strong>{order.restaurant_name}</strong>
                        <div className="table-subtext">
                          @{order.customer_username} &bull; {order.customer_phone || '—'}
                        </div>
                      </td>
                      <td>
                        <strong>&#8377;{order.final_total}</strong>
                        <div className="table-subtext">
                          {order.payment_method} &bull; {order.payment_status}
                        </div>
                        <div className="table-subtext">
                          Comm: &#8377;{order.commission_amount ?? '0.00'} ({order.commission_rate_snapshot ?? '15.00'}%)
                        </div>
                      </td>
                      <td>
                        <span className="status-pill active">
                          {order.status.replaceAll('_', ' ')}
                        </span>
                      </td>
                      <td>
                        <div className="table-actions">
                          <select
                            className="inline-table-input"
                            value={order.delivery_partner || ''}
                            onChange={(e) =>
                              handleAssignDelivery(order.order_number, e.target.value)
                            }
                          >
                            <option value="">Unassigned</option>
                            {deliveryList
                              .filter((dp) => dp.delivery_profile?.is_verified)
                              .map((dp) => (
                                <option key={dp.id} value={dp.id}>
                                  @{dp.username}
                                  {dp.delivery_profile?.is_online ? ' (Online)' : ''}
                                </option>
                              ))}
                          </select>
                          {!order.delivery_partner &&
                            ['CONFIRMED', 'PREPARING', 'READY_FOR_PICKUP'].includes(
                              order.status,
                            ) && (
                              <button
                                type="button"
                                className="btn btn-outline btn-sm"
                                onClick={() => handleAutoDispatch(order.order_number)}
                              >
                                Auto-Assign
                              </button>
                            )}
                        </div>
                        {order.status !== 'DELIVERED' && (
                          <div className="table-actions" style={{ marginTop: '0.35rem' }}>
                            <select
                              className="inline-table-input"
                              value={orderOverrideMap[order.order_number]?.status || ''}
                              onChange={(e) =>
                                setOrderOverrideMap((p) => ({
                                  ...p,
                                  [order.order_number]: {
                                    ...(p[order.order_number] || {}),
                                    status: e.target.value,
                                  },
                                }))
                              }
                            >
                              <option value="">Override...</option>
                              <option value="CONFIRMED">Confirm</option>
                              <option value="CANCELLED">Cancel</option>
                              <option value="FAILED">Mark Failed</option>
                            </select>
                            <input
                              type="text"
                              className="inline-table-input"
                              style={{ width: '110px' }}
                              placeholder="Reason"
                              value={orderOverrideMap[order.order_number]?.reason || ''}
                              onChange={(e) =>
                                setOrderOverrideMap((p) => ({
                                  ...p,
                                  [order.order_number]: {
                                    ...(p[order.order_number] || {}),
                                    reason: e.target.value,
                                  },
                                }))
                              }
                            />
                            <button
                              type="button"
                              className="btn btn-outline btn-sm"
                              onClick={() => handleOverrideOrderStatus(order.order_number)}
                            >
                              Apply
                            </button>
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {activeTab === 'commissions' && (
        <AdminCommissionsPanel
          commissionsData={commissionsData}
          deliveryAssignments={deliveryAssignments}
          onReload={loadOrdersAndPayments}
        />
      )}

      {activeTab === 'payments' && (
        <AdminPaymentsPanel payments={payments} onReload={loadOrdersAndPayments} />
      )}

      {activeTab === 'coupons' && <CouponManagerPanel restaurants={restaurants} />}

      {activeTab === 'support' && (
        <AdminSupportPanel
          tickets={supportTickets}
          adminUsers={adminUsersList}
          onReload={loadOrdersAndPayments}
        />
      )}

      {activeTab === 'reviews' && (
        <AdminReviewsPanel reviews={reviewsList} onReload={loadOrdersAndPayments} />
      )}

      {activeTab === 'notifications' && (
        <AdminNotificationsPanel
          recentNotifications={recentNotifications}
          onReload={loadOrdersAndPayments}
        />
      )}

      {activeTab === 'reports' && (
        <AdminOverviewPanel
          report={adminReport}
          period={reportPeriod}
          onPeriodChange={setReportPeriod}
          dateRange={reportDateRange}
          onDateRangeChange={setReportDateRange}
          onRefresh={loadReportOnly}
          isExporting={isExportingCsv}
          onDownloadCsv={handleDownloadCsv}
          isReportsMode
        />
      )}

      {activeTab === 'settings' && (
        <AdminSettingsAndAuditPanel
          platformSettings={platformSettings}
          settingHistory={settingHistory}
          auditLogs={auditLogs}
          users={users}
          currentUser={currentUser}
          onReload={async () => {
            await Promise.all([loadUsers(), loadOrdersAndPayments()])
          }}
        />
      )}

      {activeTab === 'delivery' && (
        <div className="menu-workspace-stack">
          <section className="panel-card">
            <div className="panel-title-row">
              <div>
                <h2>Delivery Partner Applications &amp; Fleet ({deliveryApps.length})</h2>
                <p className="panel-subtitle">
                  Inspect KYC documents, approve/reject applications, request additional documents, or suspend accounts.
                </p>
              </div>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={loadOrdersAndPayments}
              >
                Refresh
              </button>
            </div>

            {usersError && (
              <div className="alert alert-error" role="alert">
                {usersError}
              </div>
            )}

            {deliveryApps.length === 0 ? (
              <p className="muted-text">No delivery partner applications yet.</p>
            ) : (
              <div className="saved-address-list" style={{ marginTop: '1rem' }}>
                {deliveryApps.map((app) => (
                  <div key={app.id} className="saved-address-card">
                    <div className="panel-title-row">
                      <div>
                        <strong>
                          {`${app.first_name} ${app.last_name}`.trim() || app.username} (@
                          {app.username})
                        </strong>
                        <p className="table-subtext">
                          {app.email} &bull; {app.phone || 'No phone'} &bull;{' '}
                          {app.city || 'City N/A'}
                        </p>
                        <p className="table-subtext">
                          Vehicle: {app.vehicle_type} ({app.vehicle_number || 'N/A'}) &bull;
                          License: {app.license_number || 'N/A'} &bull; ID ({app.id_document_type}):{' '}
                          {app.id_document_number || 'N/A'}
                        </p>
                        <p className="table-subtext">
                          Bank: {app.bank_name || 'N/A'} &bull; Acct:{' '}
                          {app.bank_account_number || 'N/A'} &bull; IFSC:{' '}
                          {app.bank_ifsc_code || 'N/A'}
                        </p>
                        <div className="hero-actions" style={{ marginTop: '0.35rem' }}>
                          {app.profile_photo && (
                            <a
                              href={resolveMediaUrl(app.profile_photo)}
                              target="_blank"
                              rel="noreferrer"
                              className="btn btn-outline btn-sm"
                            >
                              View Photo
                            </a>
                          )}
                          {app.id_document && (
                            <a
                              href={resolveMediaUrl(app.id_document)}
                              target="_blank"
                              rel="noreferrer"
                              className="btn btn-outline btn-sm"
                            >
                              View ID Doc
                            </a>
                          )}
                          {app.license_document && (
                            <a
                              href={resolveMediaUrl(app.license_document)}
                              target="_blank"
                              rel="noreferrer"
                              className="btn btn-outline btn-sm"
                            >
                              View License Doc
                            </a>
                          )}
                        </div>
                      </div>

                      <div style={{ textAlign: 'right' }}>
                        <span
                          className={`status-pill ${app.verification_status === 'APPROVED' ? 'active' : 'inactive'}`}
                        >
                          {app.verification_status}
                        </span>
                        <div className="table-subtext" style={{ marginTop: '0.25rem' }}>
                          {app.is_online ? '● Online' : '○ Offline'} &bull;{' '}
                          {app.is_active ? 'Active' : 'Deactivated'}
                        </div>
                      </div>
                    </div>

                    <div className="saved-address-actions" style={{ marginTop: '0.5rem' }}>
                      <input
                        type="text"
                        className="inline-table-input"
                        style={{ maxWidth: '280px' }}
                        placeholder="Review note / rejection reason..."
                        value={reviewNotesMap[app.user_id] ?? app.verification_notes ?? ''}
                        onChange={(e) =>
                          setReviewNotesMap((prev) => ({
                            ...prev,
                            [app.user_id]: e.target.value,
                          }))
                        }
                      />
                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        onClick={() => handleReviewDeliveryApp(app.user_id, 'APPROVED')}
                      >
                        Approve
                      </button>
                      <button
                        type="button"
                        className="btn btn-outline btn-sm"
                        onClick={() =>
                          handleReviewDeliveryApp(app.user_id, 'DOCS_REQUESTED')
                        }
                      >
                        Request Docs
                      </button>
                      <button
                        type="button"
                        className="btn btn-outline btn-sm"
                        onClick={() => handleReviewDeliveryApp(app.user_id, 'REJECTED')}
                      >
                        Reject
                      </button>
                      <button
                        type="button"
                        className="btn btn-outline btn-sm"
                        onClick={() => handleReviewDeliveryApp(app.user_id, 'SUSPENDED')}
                      >
                        Suspend
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>

          <section className="panel-card">
            <div className="panel-title-row">
              <div>
                <h2>Delivery Operations Monitor ({deliveryAssignments.length})</h2>
                <p className="panel-subtitle">
                  Track pending, active, completed, and failed delivery assignments across the fleet.
                </p>
              </div>
              <select
                className="inline-table-input"
                value={assignmentStatusFilter}
                onChange={(e) => setAssignmentStatusFilter(e.target.value)}
              >
                <option value="">All Assignment Statuses</option>
                <option value="ASSIGNED">Assigned</option>
                <option value="ACCEPTED">Accepted</option>
                <option value="ARRIVED_AT_RESTAURANT">Arrived at Restaurant</option>
                <option value="PICKED_UP">Picked Up</option>
                <option value="OUT_FOR_DELIVERY">Out for Delivery</option>
                <option value="DELIVERED">Delivered</option>
                <option value="REJECTED">Rejected</option>
                <option value="FAILED">Failed</option>
              </select>
            </div>

            <div className="table-scroll" style={{ marginTop: '0.75rem' }}>
              <table className="users-table">
                <thead>
                  <tr>
                    <th>Order</th>
                    <th>Rider</th>
                    <th>Status</th>
                    <th>Earning</th>
                    <th>Assigned At</th>
                  </tr>
                </thead>
                <tbody>
                  {deliveryAssignments
                    .filter(
                      (a) => !assignmentStatusFilter || a.status === assignmentStatusFilter,
                    )
                    .map((a) => (
                      <tr key={a.id}>
                        <td>
                          <strong>{a.order_number}</strong>
                          <div className="table-subtext">{a.restaurant_name}</div>
                        </td>
                        <td>@{a.delivery_partner_username}</td>
                        <td>
                          <span className={`status-pill ${a.status === 'DELIVERED' ? 'active' : 'inactive'}`}>
                            {a.status}
                          </span>
                        </td>
                        <td>
                          &#8377;{a.total_earning} ({a.settlement_status})
                        </td>
                        <td>{new Date(a.assigned_at).toLocaleString()}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            </div>
          </section>
        </div>
      )}

      {activeTab === 'customers' && (
        <section className="panel-card">
          <div className="panel-title-row">
            <div>
              <h2>Registered Customers ({filteredCustomers.length})</h2>
              <p className="panel-subtitle">
                Search customers, inspect order/complaint history, or suspend/reactivate accounts cleanly.
              </p>
            </div>
            <div className="table-actions">
              <input
                type="text"
                className="inline-table-input"
                placeholder="Search customer, email, phone..."
                value={customerSearch}
                onChange={(e) => setCustomerSearch(e.target.value)}
              />
              <select
                className="inline-table-input"
                value={customerStatusFilter}
                onChange={(e) => setCustomerStatusFilter(e.target.value)}
              >
                <option value="ALL">All Statuses</option>
                <option value="ACTIVE">Active Only</option>
                <option value="SUSPENDED">Disabled Only</option>
              </select>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={loadUsers}
                disabled={isLoadingUsers}
              >
                Refresh
              </button>
            </div>
          </div>

          {inspectedCustomer && (
            <div className="saved-address-card" style={{ margin: '1rem 0' }}>
              <div className="panel-title-row">
                <div>
                  <strong>
                    Customer Insights: @{inspectedCustomer.customer.username} (
                    {inspectedCustomer.customer.email})
                  </strong>
                  <div className="table-subtext">
                    Orders placed: {inspectedCustomer.orders?.length ?? 0} &bull; Support tickets:{' '}
                    {inspectedCustomer.tickets?.length ?? 0} &bull; Reviews written:{' '}
                    {inspectedCustomer.reviews_count ?? 0}
                  </div>
                </div>
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  onClick={() => setInspectedCustomer(null)}
                >
                  Close Insights
                </button>
              </div>
              {inspectedCustomer.orders?.length > 0 && (
                <div className="table-subtext" style={{ marginTop: '0.4rem' }}>
                  Latest order: {inspectedCustomer.orders[0].order_number} (
                  {inspectedCustomer.orders[0].status}) — &#8377;
                  {inspectedCustomer.orders[0].final_total}
                </div>
              )}
            </div>
          )}

          {filteredCustomers.length === 0 ? (
            <p className="muted-text" style={{ marginTop: '0.75rem' }}>No customers match.</p>
          ) : (
            <div className="table-scroll" style={{ marginTop: '0.75rem' }}>
              <table className="users-table">
                <thead>
                  <tr>
                    <th>Customer</th>
                    <th>Phone</th>
                    <th>Joined</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {filteredCustomers.map((cust) => (
                    <tr key={cust.id}>
                      <td>
                        <strong>@{cust.username}</strong>
                        <div className="table-subtext">{cust.email || '—'}</div>
                      </td>
                      <td>{cust.phone || '—'}</td>
                      <td>{new Date(cust.date_joined).toLocaleDateString()}</td>
                      <td>
                        <span className={`status-pill ${cust.is_active ? 'active' : 'inactive'}`}>
                          {cust.is_active ? 'Active' : 'Disabled'}
                        </span>
                      </td>
                      <td>
                        <div className="table-actions">
                          <input
                            type="text"
                            className="inline-table-input"
                            style={{ width: '130px' }}
                            placeholder="Reason..."
                            value={suspensionReasonMap[cust.id] ?? ''}
                            onChange={(e) =>
                              setSuspensionReasonMap((p) => ({
                                ...p,
                                [cust.id]: e.target.value,
                              }))
                            }
                          />
                          <button
                            type="button"
                            className="btn btn-outline btn-sm"
                            onClick={() => handleInspectCustomer(cust)}
                          >
                            Inspect
                          </button>
                          <button
                            type="button"
                            className="btn btn-outline btn-sm"
                            onClick={() => handleToggleActive(cust)}
                          >
                            {cust.is_active ? 'Suspend' : 'Reactivate'}
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {activeTab === 'users' && (
        <div className="admin-grid">
          <section className="panel-card">
            <h2>Create Platform Account</h2>
            <p className="panel-subtitle">
              Create Customer, Restaurant Partner, Delivery Partner, or Platform Admin accounts.
            </p>

            <form className="auth-form" onSubmit={handleCreateUser} noValidate>
              {createStatus.text && (
                <div
                  className={`alert ${createStatus.type === 'success' ? 'alert-success' : 'alert-error'}`}
                  role="alert"
                >
                  {createStatus.text}
                </div>
              )}

              <div className="form-row-2">
                <FormField
                  id="staff-username"
                  name="username"
                  label="Username"
                  value={staffForm.username}
                  onChange={handleUserFieldChange}
                  required
                  error={staffErrors.username}
                />
                <div className="form-field">
                  <label htmlFor="staff-role">Role</label>
                  <select
                    id="staff-role"
                    name="role"
                    value={staffForm.role}
                    onChange={handleUserFieldChange}
                  >
                    <option value={ROLES.RESTAURANT}>Restaurant Partner</option>
                    <option value={ROLES.DELIVERY}>Delivery Partner</option>
                    <option value={ROLES.CUSTOMER}>Customer</option>
                    <option value={ROLES.ADMIN}>Platform Admin</option>
                  </select>
                </div>
              </div>

              {staffForm.role === ROLES.ADMIN && (
                <div className="form-field">
                  <label htmlFor="staff-admin-level">Admin Permission Level</label>
                  <select
                    id="staff-admin-level"
                    name="admin_level"
                    value={staffForm.admin_level}
                    onChange={handleUserFieldChange}
                  >
                    <option value="SUPERADMIN">Super Admin (Full Control)</option>
                    <option value="OPERATIONS">Operations Manager</option>
                    <option value="SUPPORT">Support &amp; Moderation</option>
                  </select>
                </div>
              )}

              <div className="form-row-2">
                <FormField
                  id="staff-first-name"
                  name="first_name"
                  label="First Name"
                  value={staffForm.first_name}
                  onChange={handleUserFieldChange}
                  error={staffErrors.first_name}
                />
                <FormField
                  id="staff-last-name"
                  name="last_name"
                  label="Last Name"
                  value={staffForm.last_name}
                  onChange={handleUserFieldChange}
                  error={staffErrors.last_name}
                />
              </div>

              <div className="form-row-2">
                <FormField
                  id="staff-email"
                  name="email"
                  label="Email"
                  type="email"
                  value={staffForm.email}
                  onChange={handleUserFieldChange}
                  required
                  error={staffErrors.email}
                />
                <FormField
                  id="staff-phone"
                  name="phone"
                  label="Phone"
                  type="tel"
                  value={staffForm.phone}
                  onChange={handleUserFieldChange}
                  error={staffErrors.phone}
                />
              </div>

              <FormField
                id="staff-password"
                name="password"
                label="Temporary Password"
                type="password"
                value={staffForm.password}
                onChange={handleUserFieldChange}
                required
                error={staffErrors.password}
              />

              <button
                type="submit"
                className="btn btn-primary"
                disabled={isCreatingUser}
              >
                {isCreatingUser ? 'Creating...' : 'Create Account'}
              </button>
            </form>
          </section>

          <section className="panel-card">
            <div className="panel-title-row">
              <div>
                <h2>All Accounts ({users.length})</h2>
                <p className="panel-subtitle">Live list from PostgreSQL via Django REST API.</p>
              </div>
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={loadUsers}
                disabled={isLoadingUsers}
              >
                Refresh
              </button>
            </div>

            {usersError && (
              <div className="alert alert-error" role="alert">
                {usersError}
              </div>
            )}

            {isLoadingUsers ? (
              <p className="muted-text">Loading accounts...</p>
            ) : users.length === 0 ? (
              <p className="muted-text">No accounts found.</p>
            ) : (
              <div className="table-scroll">
                <table className="users-table">
                  <thead>
                    <tr>
                      <th>User</th>
                      <th>Role</th>
                      <th>Phone</th>
                      <th>Status</th>
                      <th>Action</th>
                    </tr>
                  </thead>
                  <tbody>
                    {users.map((item) => {
                      const effectiveRole = item.is_superuser ? ROLES.ADMIN : item.role
                      const isSelf = item.id === currentUser?.id
                      return (
                        <tr key={item.id}>
                          <td>
                            <strong>@{item.username}</strong>
                            <div className="table-subtext">{item.email || '—'}</div>
                          </td>
                          <td>
                            <span className="role-badge" data-role={effectiveRole}>
                              {ROLE_LABELS[effectiveRole] || effectiveRole}
                            </span>
                          </td>
                          <td>{item.phone || '—'}</td>
                          <td>
                            <span className={`status-pill ${item.is_active ? 'active' : 'inactive'}`}>
                              {item.is_active ? 'Active' : 'Disabled'}
                            </span>
                          </td>
                          <td>
                            <button
                              type="button"
                              className="btn btn-outline btn-sm"
                              disabled={isSelf}
                              onClick={() => handleToggleActive(item)}
                              title={isSelf ? 'You cannot disable your own account' : undefined}
                            >
                              {item.is_active ? 'Disable' : 'Enable'}
                            </button>
                          </td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  )
}
