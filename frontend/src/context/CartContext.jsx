import { createContext, useCallback, useEffect, useMemo, useState } from 'react'
import { useAuth } from '../hooks/useAuth'
import { cartService } from '../services/cartService'
import { orderService } from '../services/orderService'
import { ROLES } from '../utils/authStorage'

export const CartContext = createContext(null)

export function CartProvider({ children }) {
  const { isAuthenticated, role } = useAuth()
  const isCustomer = isAuthenticated && role === ROLES.CUSTOMER

  const [cart, setCart] = useState(null)
  const [isLoadingCart, setIsLoadingCart] = useState(false)
  const [conflictPrompt, setConflictPrompt] = useState(null)
  const [unreadNotifications, setUnreadNotifications] = useState(0)

  const refreshCart = useCallback(async () => {
    if (!isCustomer) {
      setCart(null)
      return null
    }
    setIsLoadingCart(true)
    try {
      const data = await cartService.getCart()
      setCart(data)
      return data
    } catch {
      return null
    } finally {
      setIsLoadingCart(false)
    }
  }, [isCustomer])

  const refreshNotificationsCount = useCallback(async () => {
    if (!isAuthenticated) {
      setUnreadNotifications(0)
      return 0
    }
    try {
      const list = await orderService.listNotifications()
      const unread = list.filter((n) => !n.is_read).length
      setUnreadNotifications(unread)
      return unread
    } catch {
      return 0
    }
  }, [isAuthenticated])

  useEffect(() => {
    refreshCart()
    refreshNotificationsCount()
  }, [refreshCart, refreshNotificationsCount])

  const addItem = useCallback(
    async (productId, quantity = 1, replaceCart = false) => {
      try {
        const updated = await cartService.addItem(productId, quantity, replaceCart)
        setCart(updated)
        setConflictPrompt(null)
        return { ok: true, cart: updated }
      } catch (error) {
        if (error?.response?.status === 409 && error?.response?.data?.code === 'DIFFERENT_RESTAURANT') {
          setConflictPrompt({
            productId,
            quantity,
            currentRestaurant: error.response.data.current_restaurant_name,
            newRestaurant: error.response.data.new_restaurant_name,
            message: error.response.data.detail,
          })
          return { ok: false, conflict: true }
        }
        throw error
      }
    },
    [],
  )

  const confirmReplaceCart = useCallback(async () => {
    if (!conflictPrompt) return null
    const res = await addItem(conflictPrompt.productId, conflictPrompt.quantity, true)
    setConflictPrompt(null)
    return res
  }, [conflictPrompt, addItem])

  const updateItemQuantity = useCallback(async (itemId, quantity) => {
    const updated = await cartService.updateItem(itemId, quantity)
    setCart(updated)
    return updated
  }, [])

  const removeItem = useCallback(async (itemId) => {
    const updated = await cartService.removeItem(itemId)
    setCart(updated)
    return updated
  }, [])

  const applyCoupon = useCallback(async (code) => {
    const updated = await cartService.applyCoupon(code)
    setCart(updated)
    return updated
  }, [])

  const removeCoupon = useCallback(async () => {
    const updated = await cartService.removeCoupon()
    setCart(updated)
    return updated
  }, [])

  const clearCart = useCallback(async () => {
    const updated = await cartService.clearCart()
    setCart(updated)
    return updated
  }, [])

  const itemQuantitiesByProductId = useMemo(() => {
    const map = {}
    if (cart?.items) {
      cart.items.forEach((item) => {
        if (item.product?.id) {
          map[item.product.id] = { itemId: item.id, quantity: item.quantity }
        }
      })
    }
    return map
  }, [cart])

  const totalItems = Number(cart?.totals?.total_items || 0)

  const value = useMemo(
    () => ({
      cart,
      totalItems,
      isLoadingCart,
      conflictPrompt,
      unreadNotifications,
      itemQuantitiesByProductId,
      refreshCart,
      refreshNotificationsCount,
      addItem,
      confirmReplaceCart,
      dismissConflict: () => setConflictPrompt(null),
      updateItemQuantity,
      removeItem,
      applyCoupon,
      removeCoupon,
      clearCart,
    }),
    [
      cart,
      totalItems,
      isLoadingCart,
      conflictPrompt,
      unreadNotifications,
      itemQuantitiesByProductId,
      refreshCart,
      refreshNotificationsCount,
      addItem,
      confirmReplaceCart,
      updateItemQuantity,
      removeItem,
      applyCoupon,
      removeCoupon,
      clearCart,
    ],
  )

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}
