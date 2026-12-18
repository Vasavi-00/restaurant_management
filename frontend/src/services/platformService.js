import api from './api'

function _cleanParams(params = {}) {
  return Object.fromEntries(
    Object.entries(params).filter(
      ([, v]) => v !== '' && v !== null && v !== undefined,
    ),
  )
}

export const platformService = {
  async getPublicSettings() {
    const { data } = await api.get('/platform/settings/public/')
    return data
  },

  async adminGetSettings() {
    const { data } = await api.get('/platform/settings/')
    return data
  },

  async adminUpdateSettings(payload) {
    const { data } = await api.patch('/platform/settings/', payload)
    return data
  },

  async adminGetSettingHistory() {
    const { data } = await api.get('/platform/settings/history/')
    return Array.isArray(data) ? data : data.results || []
  },

  async adminListAuditLogs(params = {}) {
    const { data } = await api.get('/platform/audit-logs/', {
      params: _cleanParams(params),
    })
    return Array.isArray(data) ? data : data.results || []
  },

  // Unified support & complaints
  async listMyTickets() {
    const { data } = await api.get('/platform/support/tickets/')
    return Array.isArray(data) ? data : data.results || []
  },

  async createTicket(payload) {
    const { data } = await api.post('/platform/support/tickets/', payload)
    return data
  },

  async adminListTickets(params = {}) {
    const { data } = await api.get('/platform/support/admin/tickets/', {
      params: _cleanParams(params),
    })
    return Array.isArray(data) ? data : data.results || []
  },

  async adminUpdateTicket(id, payload) {
    const { data } = await api.patch(`/platform/support/admin/tickets/${id}/`, payload)
    return data
  },

  // Commissions & Restaurant Settlements
  async adminGetCommissions() {
    const { data } = await api.get('/platform/commissions/')
    return data
  },

  async adminUpdateRestaurantCommission(restaurantId, commissionPercentage, reason = '') {
    const { data } = await api.post(
      `/platform/commissions/restaurants/${restaurantId}/`,
      { commission_percentage: commissionPercentage, reason },
    )
    return data
  },

  async adminCreateRestaurantSettlement(restaurantId, payoutNotes = '', markSettled = true) {
    const { data } = await api.post(
      `/platform/settlements/restaurants/${restaurantId}/`,
      { payout_notes: payoutNotes, mark_settled: markSettled },
    )
    return data
  },

  async adminMarkSettlementSettled(settlementId, payoutNotes = '') {
    const { data } = await api.post(`/platform/settlements/${settlementId}/settle/`, {
      payout_notes: payoutNotes,
    })
    return data
  },

  // Customer & Restaurant deep insights
  async adminGetCustomerDetail(customerId) {
    const { data } = await api.get(`/platform/customers/${customerId}/`)
    return data
  },

  async adminGetRestaurantInsights(restaurantId) {
    const { data } = await api.get(`/platform/restaurants/${restaurantId}/insights/`)
    return data
  },

  // Review moderation
  async adminListReviews(params = {}) {
    const { data } = await api.get('/reviews/admin/all/', {
      params: _cleanParams(params),
    })
    return Array.isArray(data) ? data : data.results || []
  },

  async adminModerateReview(reviewId, isHidden, moderationReason = '') {
    const { data } = await api.post(`/reviews/admin/${reviewId}/moderate/`, {
      is_hidden: isHidden,
      moderation_reason: moderationReason,
    })
    return data
  },

  // Broadcast notifications
  async adminListNotifications() {
    const { data } = await api.get('/notifications/admin/announce/')
    return Array.isArray(data) ? data : []
  },

  async adminBroadcastAnnouncement(payload) {
    const { data } = await api.post('/notifications/admin/announce/', payload)
    return data
  },

  // Download CSV report with JWT authorization header
  async adminDownloadCsv(type = 'orders', params = {}) {
    const response = await api.get('/reports/admin/export/', {
      params: { type, ..._cleanParams(params) },
      responseType: 'blob',
    })
    const url = window.URL.createObjectURL(new Blob([response.data], { type: 'text/csv' }))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `zestora_${type}_report.csv`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  },
}
