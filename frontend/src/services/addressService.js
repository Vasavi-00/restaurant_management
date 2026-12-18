import api from './api'

export const addressService = {
  async listAddresses() {
    const { data } = await api.get('/addresses/')
    return data
  },

  async createAddress(payload) {
    const { data } = await api.post('/addresses/', payload)
    return data
  },

  async updateAddress(id, payload) {
    const { data } = await api.patch(`/addresses/${id}/`, payload)
    return data
  },

  async deleteAddress(id) {
    await api.delete(`/addresses/${id}/`)
  },

  async setDefaultAddress(id) {
    const { data } = await api.post(`/addresses/${id}/set-default/`)
    return data
  },
}
