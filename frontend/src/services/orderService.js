import api from './api'

export const orderService = {
  async listMyOrders(scope = '') {
    const { data } = await api.get('/orders/', {
      params: scope ? { scope } : {},
    })
    return Array.isArray(data) ? data : data.results || []
  },

  async getMyOrder(orderNumber) {
    const { data } = await api.get(`/orders/${orderNumber}/`)
    return data
  },

  async checkout(payload) {
    const { data } = await api.post('/orders/checkout/', payload)
    return data
  },

  async cancelOrder(orderNumber, reason) {
    const { data } = await api.post(`/orders/${orderNumber}/cancel/`, { reason })
    return data
  },

  async getPaymentConfig() {
    const { data } = await api.get('/payments/config/')
    return data
  },

  async listPaymentHistory() {
    const { data } = await api.get('/payments/history/')
    return Array.isArray(data) ? data : data.results || []
  },

  async createRazorpayOrder(orderNumber) {
    const { data } = await api.post('/payments/razorpay/create-order/', {
      order_number: orderNumber,
    })
    return data
  },

  async verifyRazorpayPayment(payload) {
    const { data } = await api.post('/payments/razorpay/verify/', payload)
    return data
  },

  async listNotifications() {
    const { data } = await api.get('/notifications/')
    return Array.isArray(data) ? data : data.results || []
  },

  async markNotificationRead(id) {
    const { data } = await api.post(`/notifications/${id}/read/`)
    return data
  },

  async markAllNotificationsRead() {
    const { data } = await api.post('/notifications/read-all/')
    return data
  },

  async listRestaurantReviews(slug) {
    const { data } = await api.get(`/reviews/restaurant/${slug}/`)
    return Array.isArray(data) ? data : data.results || []
  },

  async submitReview(payload) {
    const { data } = await api.post('/reviews/', payload)
    return data
  },

  async listFavoriteRestaurants() {
    const { data } = await api.get('/reviews/favorites/restaurants/')
    return Array.isArray(data) ? data : data.results || []
  },

  async toggleFavoriteRestaurant(restaurantId) {
    const { data } = await api.post('/reviews/favorites/restaurants/', {
      restaurant_id: restaurantId,
    })
    return data
  },

  async listFavoriteProducts() {
    const { data } = await api.get('/reviews/favorites/products/')
    return Array.isArray(data) ? data : data.results || []
  },

  async toggleFavoriteProduct(productId) {
    const { data } = await api.post('/reviews/favorites/products/', {
      product_id: productId,
    })
    return data
  },

  // Partner, Delivery & Admin endpoints
  async partnerListOrders() {
    const { data } = await api.get('/orders/partner/')
    return Array.isArray(data) ? data : data.results || []
  },

  async partnerUpdateOrderStatus(orderNumber, status, reason = '') {
    const { data } = await api.post(`/orders/partner/${orderNumber}/status/`, {
      status,
      reason,
    })
    return data
  },

  async deliveryListOrders() {
    const { data } = await api.get('/orders/delivery/')
    return Array.isArray(data) ? data : data.results || []
  },

  async deliveryUpdateOrderStatus(orderNumber, status, note = '') {
    const { data } = await api.post(`/orders/delivery/${orderNumber}/status/`, {
      status,
      note,
    })
    return data
  },

  async adminListOrders(params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined),
    )
    const { data } = await api.get('/orders/admin/all/', { params: cleanParams })
    return Array.isArray(data) ? data : data.results || []
  },

  async adminOverrideOrderStatus(orderNumber, status, reason) {
    const { data } = await api.post(`/orders/admin/${orderNumber}/status/`, {
      status,
      reason,
    })
    return data
  },

  async adminAssignDelivery(orderNumber, deliveryPartnerId) {
    const { data } = await api.post(`/orders/admin/${orderNumber}/assign-delivery/`, {
      delivery_partner_id: deliveryPartnerId,
    })
    return data
  },

  async adminListPayments(params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined),
    )
    const { data } = await api.get('/payments/admin/transactions/', { params: cleanParams })
    return Array.isArray(data) ? data : data.results || []
  },

  async adminRefundPayment(txId, reason = '') {
    const { data } = await api.post(`/payments/admin/transactions/${txId}/refund/`, { reason })
    return data
  },

  async getAdminReportsOverview(params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(([, v]) => v !== '' && v !== null && v !== undefined),
    )
    const { data } = await api.get('/reports/admin/overview/', { params: cleanParams })
    return data
  },

  async getPartnerReportsOverview() {
    const { data } = await api.get('/reports/partner/overview/')
    return data
  },

  async adminListCoupons() {
    const { data } = await api.get('/coupons/admin/manage/')
    return Array.isArray(data) ? data : data.results || []
  },

  async adminCreateCoupon(payload) {
    const { data } = await api.post('/coupons/admin/manage/', payload)
    return data
  },

  async adminUpdateCoupon(id, payload) {
    const { data } = await api.patch(`/coupons/admin/manage/${id}/`, payload)
    return data
  },

  async adminDeleteCoupon(id) {
    await api.delete(`/coupons/admin/manage/${id}/`)
  },
}
