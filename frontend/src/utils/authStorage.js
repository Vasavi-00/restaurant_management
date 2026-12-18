const ACCESS_TOKEN_KEY = 'rm_access_token'
const REFRESH_TOKEN_KEY = 'rm_refresh_token'
const USER_KEY = 'rm_user'

export const ROLES = {
  CUSTOMER: 'CUSTOMER',
  RESTAURANT: 'RESTAURANT',
  DELIVERY: 'DELIVERY',
  ADMIN: 'ADMIN',
}

export const ROLE_LABELS = {
  CUSTOMER: 'Customer',
  RESTAURANT: 'Restaurant Partner',
  DELIVERY: 'Delivery Partner',
  ADMIN: 'Platform Admin',
}

export function getAccessToken() {
  return localStorage.getItem(ACCESS_TOKEN_KEY)
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_TOKEN_KEY)
}

export function getStoredUser() {
  try {
    const raw = localStorage.getItem(USER_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export function setAuthSession({ access, refresh, user }) {
  if (access) localStorage.setItem(ACCESS_TOKEN_KEY, access)
  if (refresh) localStorage.setItem(REFRESH_TOKEN_KEY, refresh)
  if (user) localStorage.setItem(USER_KEY, JSON.stringify(user))
}

export function updateStoredUser(user) {
  if (user) {
    localStorage.setItem(USER_KEY, JSON.stringify(user))
  }
}

export function clearAuthSession() {
  localStorage.removeItem(ACCESS_TOKEN_KEY)
  localStorage.removeItem(REFRESH_TOKEN_KEY)
  localStorage.removeItem(USER_KEY)
}

export function getEffectiveRole(user) {
  if (!user) return null
  if (user.is_superuser) return ROLES.ADMIN
  return user.role || ROLES.CUSTOMER
}

export function getDashboardPath(user) {
  const role = getEffectiveRole(user)
  switch (role) {
    case ROLES.ADMIN:
      return '/admin'
    case ROLES.RESTAURANT:
      return '/partner'
    case ROLES.DELIVERY:
      return '/delivery'
    case ROLES.CUSTOMER:
    default:
      return '/customer'
  }
}

export function extractApiErrors(error, fallbackMessage = 'Something went wrong. Please try again.') {
  const data = error?.response?.data
  if (!data) {
    return {
      message: error?.message === 'Network Error'
        ? 'Cannot reach the backend server. Make sure Django is running on port 8000.'
        : fallbackMessage,
      fieldErrors: {},
    }
  }

  if (typeof data === 'string') {
    return { message: data, fieldErrors: {} }
  }

  const fieldErrors = {}
  let message = ''

  if (typeof data.detail === 'string') {
    message = data.detail
  } else if (Array.isArray(data.non_field_errors) && data.non_field_errors.length > 0) {
    message = data.non_field_errors.join(' ')
  }

  for (const [key, value] of Object.entries(data)) {
    if (key === 'detail' || key === 'non_field_errors') continue
    if (Array.isArray(value)) {
      fieldErrors[key] = value.join(' ')
    } else if (typeof value === 'string') {
      fieldErrors[key] = value
    }
  }

  if (!message) {
    const firstFieldMessage = Object.values(fieldErrors)[0]
    message = firstFieldMessage || fallbackMessage
  }

  return { message, fieldErrors }
}

