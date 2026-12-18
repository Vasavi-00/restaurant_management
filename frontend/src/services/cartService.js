import api from './api'

export const cartService = {
  async getCart() {
    const { data } = await api.get('/cart/')
    return data
  },

  async addItem(productId, quantity = 1, replaceCart = false) {
    const { data } = await api.post('/cart/items/', {
      product_id: productId,
      quantity,
      replace_cart: replaceCart,
    })
    return data
  },

  async updateItem(itemId, quantity) {
    const { data } = await api.patch(`/cart/items/${itemId}/`, { quantity })
    return data
  },

  async removeItem(itemId) {
    const { data } = await api.delete(`/cart/items/${itemId}/`)
    return data
  },

  async applyCoupon(code) {
    const { data } = await api.post('/cart/apply-coupon/', { code })
    return data
  },

  async removeCoupon() {
    const { data } = await api.post('/cart/remove-coupon/')
    return data
  },

  async clearCart() {
    const { data } = await api.delete('/cart/clear/')
    return data
  },

  async listCoupons(restaurantId = null) {
    const { data } = await api.get('/coupons/', {
      params: restaurantId ? { restaurant: restaurantId } : {},
    })
    return Array.isArray(data) ? data : data.results || []
  },
}
