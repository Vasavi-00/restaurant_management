import api from './api'

export const deliveryService = {
  async getDashboard() {
    const { data } = await api.get('/delivery/dashboard/')
    return data
  },

  async getProfile() {
    const { data } = await api.get('/delivery/profile/')
    return data
  },

  async updateProfile(payload) {
    const { data } = await api.patch('/delivery/profile/', payload)
    return data
  },

  async toggleAvailability(isOnline) {
    const { data } = await api.post('/delivery/availability/', { is_online: isOnline })
    return data
  },

  async listAssignments(params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(
        ([, val]) => val !== '' && val !== null && val !== undefined,
      ),
    )
    const { data } = await api.get('/delivery/assignments/', { params: cleanParams })
    return Array.isArray(data) ? data : data.results || []
  },

  async respondAssignment(assignmentId, action, reason = '') {
    const { data } = await api.post(`/delivery/assignments/${assignmentId}/respond/`, {
      action,
      reason,
    })
    return data
  },

  async advanceStage(assignmentId, payload) {
    const { data } = await api.post(`/delivery/assignments/${assignmentId}/stage/`, payload)
    return data
  },

  async updateLocation(assignmentId, latitude, longitude) {
    const { data } = await api.post(`/delivery/assignments/${assignmentId}/location/`, {
      latitude,
      longitude,
    })
    return data
  },

  async getEarnings() {
    const { data } = await api.get('/delivery/earnings/')
    return data
  },

  async listSupportTickets() {
    const { data } = await api.get('/delivery/support/')
    return Array.isArray(data) ? data : data.results || []
  },

  async createSupportTicket(payload) {
    const { data } = await api.post('/delivery/support/', payload)
    return data
  },

  // Admin verification & dispatch endpoints
  async adminListApplications(statusFilter = '') {
    const { data } = await api.get('/delivery/admin/applications/', {
      params: statusFilter ? { verification_status: statusFilter } : {},
    })
    return Array.isArray(data) ? data : data.results || []
  },

  async adminListAssignments(params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined),
    )
    const { data } = await api.get('/delivery/admin/assignments/', { params: cleanParams })
    return Array.isArray(data) ? data : data.results || []
  },

  async adminReviewApplication(userId, payload) {
    const { data } = await api.post(
      `/delivery/admin/applications/${userId}/review/`,
      payload,
    )
    return data
  },

  async adminAutoDispatch(orderNumber) {
    const { data } = await api.post(`/delivery/admin/auto-dispatch/${orderNumber}/`)
    return data
  },

  async adminSettleEarning(assignmentId) {
    const { data } = await api.post(`/delivery/admin/settlements/${assignmentId}/settle/`)
    return data
  },
}
