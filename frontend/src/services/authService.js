import api from './api'

export const authService = {
  async register(payload) {
    const { data } = await api.post('/accounts/register/', payload)
    return data
  },

  async registerPartner(payload) {
    const { data } = await api.post('/accounts/register/partner/', payload)
    return data
  },

  async registerDelivery(payload) {
    const { data } = await api.post('/accounts/register/delivery/', payload)
    return data
  },

  async login(credentials) {
    const { data } = await api.post('/accounts/login/', credentials)
    return data
  },

  async logout(refresh) {
    const { data } = await api.post('/accounts/logout/', { refresh })
    return data
  },

  async getProfile() {
    const { data } = await api.get('/accounts/profile/')
    return data
  },

  async updateProfile(payload) {
    const { data } = await api.patch('/accounts/profile/', payload)
    return data
  },

  async getDeliveryProfile() {
    const { data } = await api.get('/accounts/delivery/profile/')
    return data
  },

  async updateDeliveryProfile(payload) {
    const { data } = await api.patch('/accounts/delivery/profile/', payload)
    return data
  },

  async changePassword(payload) {
    const { data } = await api.post('/accounts/change-password/', payload)
    return data
  },

  async requestPasswordReset(email) {
    const { data } = await api.post('/accounts/password-reset/', { email })
    return data
  },

  async confirmPasswordReset(payload) {
    const { data } = await api.post('/accounts/password-reset/confirm/', payload)
    return data
  },

  async listUsers() {
    const { data } = await api.get('/accounts/users/')
    return data
  },

  async createUser(payload) {
    const { data } = await api.post('/accounts/users/', payload)
    return data
  },

  async updateUser(userId, payload) {
    const { data } = await api.patch(`/accounts/users/${userId}/`, payload)
    return data
  },
}
