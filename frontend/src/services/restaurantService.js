import api from './api'

export const restaurantService = {
  async listRestaurants(params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(
        ([, value]) => value !== '' && value !== null && value !== undefined,
      ),
    )
    const { data } = await api.get('/restaurants/', { params: cleanParams })
    return data
  },

  async getRestaurantBySlug(slug) {
    const { data } = await api.get(`/restaurants/${slug}/`)
    return data
  },

  async getLocations() {
    const { data } = await api.get('/restaurants/locations/')
    return data
  },

  async partnerGetMyRestaurant() {
    const { data } = await api.get('/restaurants/partner/my-restaurant/')
    return data
  },

  async partnerRegisterMyRestaurant(formData) {
    const { data } = await api.post('/restaurants/partner/my-restaurant/', formData)
    return data
  },

  async partnerUpdateMyRestaurant(payload) {
    const { data } = await api.patch('/restaurants/partner/my-restaurant/', payload)
    return data
  },

  async adminListRestaurants(params = {}) {
    const { data } = await api.get('/restaurants/admin/manage/', { params })
    return data
  },

  async adminCreateRestaurant(formData) {
    const { data } = await api.post('/restaurants/admin/manage/', formData)
    return data
  },

  async adminUpdateRestaurant(id, payload) {
    const { data } = await api.patch(`/restaurants/admin/manage/${id}/`, payload)
    return data
  },

  async adminReviewRestaurant(id, action, reason = '') {
    const { data } = await api.post(`/restaurants/admin/manage/${id}/review/`, {
      action,
      reason,
    })
    return data
  },

  async adminDeleteRestaurant(id) {
    await api.delete(`/restaurants/admin/manage/${id}/`)
  },
}
