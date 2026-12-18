import api from './api'

export const menuService = {
  async listCategories() {
    const { data } = await api.get('/menu/categories/')
    return Array.isArray(data) ? data : data.results || []
  },

  async adminListCategories() {
    const { data } = await api.get('/menu/admin/categories/')
    return Array.isArray(data) ? data : data.results || []
  },

  async adminCreateCategory(formData) {
    const { data } = await api.post('/menu/admin/categories/', formData)
    return data
  },

  async adminUpdateCategory(id, payload) {
    const { data } = await api.patch(`/menu/admin/categories/${id}/`, payload)
    return data
  },

  async adminDeleteCategory(id) {
    await api.delete(`/menu/admin/categories/${id}/`)
  },

  async listProducts(params = {}) {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(
        ([, value]) => value !== '' && value !== null && value !== undefined,
      ),
    )
    const { data } = await api.get('/products/', { params: cleanParams })
    return data
  },

  async partnerListProducts(params = {}) {
    const { data } = await api.get('/products/partner/my-products/', { params })
    return Array.isArray(data) ? data : data.results || []
  },

  async partnerCreateProduct(formData) {
    const { data } = await api.post('/products/partner/my-products/', formData)
    return data
  },

  async partnerUpdateProduct(id, payload) {
    const { data } = await api.patch(`/products/partner/my-products/${id}/`, payload)
    return data
  },

  async partnerDeleteProduct(id) {
    await api.delete(`/products/partner/my-products/${id}/`)
  },

  async partnerGenerateAIMenu(payload) {
    const { data } = await api.post('/products/partner/ai-menu-agent/', payload)
    return data
  },

  async partnerCommitAIMenu(payload) {
    const { data } = await api.post('/products/partner/ai-menu-agent/commit/', payload)
    return data
  },

  async adminListProducts(params = {}) {
    const { data } = await api.get('/products/admin/manage/', { params })
    return Array.isArray(data) ? data : data.results || []
  },

  async adminCreateProduct(formData) {
    const { data } = await api.post('/products/admin/manage/', formData)
    return data
  },

  async adminUpdateProduct(id, payload) {
    const { data } = await api.patch(`/products/admin/manage/${id}/`, payload)
    return data
  },

  async adminDeleteProduct(id) {
    await api.delete(`/products/admin/manage/${id}/`)
  },
}
