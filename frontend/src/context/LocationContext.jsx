import { createContext, useCallback, useEffect, useMemo, useState } from 'react'
import { useAuth } from '../hooks/useAuth'
import { addressService } from '../services/addressService'
import { restaurantService } from '../services/restaurantService'

const LOCATION_STORAGE_KEY = 'zestora_delivery_location'

function readStoredLocation() {
  try {
    const raw = localStorage.getItem(LOCATION_STORAGE_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export const LocationContext = createContext(null)

export function LocationProvider({ children }) {
  const { isAuthenticated } = useAuth()
  const [selectedLocation, setSelectedLocation] = useState(() => readStoredLocation())
  const [savedAddresses, setSavedAddresses] = useState([])
  const [serviceLocations, setServiceLocations] = useState({
    cities: [],
    areas: [],
    cuisines: [],
  })
  const [isLocationModalOpen, setIsLocationModalOpen] = useState(false)
  const [isLoadingAddresses, setIsLoadingAddresses] = useState(false)

  const persistLocation = useCallback((loc) => {
    setSelectedLocation(loc)
    if (loc) {
      localStorage.setItem(LOCATION_STORAGE_KEY, JSON.stringify(loc))
    } else {
      localStorage.removeItem(LOCATION_STORAGE_KEY)
    }
  }, [])

  const loadServiceLocations = useCallback(async () => {
    try {
      const data = await restaurantService.getLocations()
      setServiceLocations({
        cities: data.cities || [],
        areas: data.areas || [],
        cuisines: data.cuisines || [],
      })
    } catch {
      // Leave empty if backend unreachable
    }
  }, [])

  const refreshAddresses = useCallback(async () => {
    if (!isAuthenticated) {
      setSavedAddresses([])
      return []
    }
    setIsLoadingAddresses(true)
    try {
      const data = await addressService.listAddresses()
      const list = Array.isArray(data) ? data : data.results || []
      setSavedAddresses(list)

      const stored = readStoredLocation()
      if (!stored && list.length > 0) {
        const defaultAddr = list.find((item) => item.is_default) || list[0]
        persistLocation({
          addressId: defaultAddr.id,
          label: defaultAddr.label,
          area: defaultAddr.area,
          city: defaultAddr.city,
          formatted: defaultAddr.formatted_address,
        })
      }
      return list
    } catch {
      return []
    } finally {
      setIsLoadingAddresses(false)
    }
  }, [isAuthenticated, persistLocation])

  useEffect(() => {
    loadServiceLocations()
  }, [loadServiceLocations])

  useEffect(() => {
    refreshAddresses()
  }, [refreshAddresses])

  const selectManualLocation = useCallback(
    ({ area = '', city = '' }) => {
      const cleanArea = area.trim()
      const cleanCity = city.trim()
      if (!cleanArea && !cleanCity) {
        persistLocation(null)
        return
      }
      persistLocation({
        addressId: null,
        label: 'Selected Area',
        area: cleanArea,
        city: cleanCity,
        formatted: [cleanArea, cleanCity].filter(Boolean).join(', '),
      })
    },
    [persistLocation],
  )

  const selectSavedAddress = useCallback(
    (address) => {
      if (!address) return
      persistLocation({
        addressId: address.id,
        label: address.label,
        area: address.area,
        city: address.city,
        formatted: address.formatted_address,
      })
    },
    [persistLocation],
  )

  const clearLocation = useCallback(() => {
    persistLocation(null)
  }, [persistLocation])

  const value = useMemo(
    () => ({
      selectedLocation,
      savedAddresses,
      serviceLocations,
      isLocationModalOpen,
      isLoadingAddresses,
      openLocationModal: () => setIsLocationModalOpen(true),
      closeLocationModal: () => setIsLocationModalOpen(false),
      selectManualLocation,
      selectSavedAddress,
      clearLocation,
      refreshAddresses,
      loadServiceLocations,
    }),
    [
      selectedLocation,
      savedAddresses,
      serviceLocations,
      isLocationModalOpen,
      isLoadingAddresses,
      selectManualLocation,
      selectSavedAddress,
      clearLocation,
      refreshAddresses,
      loadServiceLocations,
    ],
  )

  return (
    <LocationContext.Provider value={value}>{children}</LocationContext.Provider>
  )
}
