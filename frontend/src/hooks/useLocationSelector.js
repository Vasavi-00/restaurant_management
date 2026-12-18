import { useContext } from 'react'
import { LocationContext } from '../context/LocationContext'

export function useLocationSelector() {
  const context = useContext(LocationContext)
  if (!context) {
    throw new Error('useLocationSelector must be used within a LocationProvider')
  }
  return context
}
