import { useState } from 'react'
import { useAuth } from '../hooks/useAuth'
import { useLocationSelector } from '../hooks/useLocationSelector'
import { addressService } from '../services/addressService'
import { extractApiErrors } from '../utils/authStorage'
import { FormField } from './FormField'

const EMPTY_ADDRESS_FORM = {
  label: 'HOME',
  full_name: '',
  phone: '',
  house_number: '',
  street: '',
  area: '',
  city: '',
  state: '',
  postal_code: '',
  delivery_instructions: '',
  is_default: false,
}

export function LocationModal() {
  const { isAuthenticated, user } = useAuth()
  const {
    isLocationModalOpen,
    closeLocationModal,
    selectedLocation,
    savedAddresses,
    serviceLocations,
    isLoadingAddresses,
    selectManualLocation,
    selectSavedAddress,
    clearLocation,
    refreshAddresses,
  } = useLocationSelector()

  const [searchQuery, setSearchQuery] = useState('')
  const [manualArea, setManualArea] = useState('')
  const [manualCity, setManualCity] = useState('')
  const [showAddForm, setShowAddForm] = useState(false)
  const [editingId, setEditingId] = useState(null)
  const [addressForm, setAddressForm] = useState(EMPTY_ADDRESS_FORM)
  const [formErrors, setFormErrors] = useState({})
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })
  const [isSaving, setIsSaving] = useState(false)

  if (!isLocationModalOpen) return null

  const filteredAreas = serviceLocations.areas.filter((item) => {
    if (!searchQuery.trim()) return true
    const q = searchQuery.trim().toLowerCase()
    return (
      item.area.toLowerCase().includes(q) || item.city.toLowerCase().includes(q)
    )
  })

  function openNewAddressForm() {
    setEditingId(null)
    setAddressForm({
      ...EMPTY_ADDRESS_FORM,
      full_name: [user?.first_name, user?.last_name].filter(Boolean).join(' ') || user?.username || '',
      phone: user?.phone || '',
    })
    setFormErrors({})
    setStatusMsg({ type: '', text: '' })
    setShowAddForm(true)
  }

  function openEditAddressForm(addr) {
    setEditingId(addr.id)
    setAddressForm({
      label: addr.label || 'HOME',
      full_name: addr.full_name || '',
      phone: addr.phone || '',
      house_number: addr.house_number || '',
      street: addr.street || '',
      area: addr.area || '',
      city: addr.city || '',
      state: addr.state || '',
      postal_code: addr.postal_code || '',
      delivery_instructions: addr.delivery_instructions || '',
      is_default: Boolean(addr.is_default),
    })
    setFormErrors({})
    setStatusMsg({ type: '', text: '' })
    setShowAddForm(true)
  }

  function handleAddressChange(event) {
    const { name, value, type, checked } = event.target
    setAddressForm((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
    }))
    setFormErrors((prev) => ({ ...prev, [name]: '' }))
    setStatusMsg({ type: '', text: '' })
  }

  async function handleSaveAddress(event) {
    event.preventDefault()
    setIsSaving(true)
    setFormErrors({})
    setStatusMsg({ type: '', text: '' })

    try {
      const saved = editingId
        ? await addressService.updateAddress(editingId, addressForm)
        : await addressService.createAddress(addressForm)
      await refreshAddresses()
      selectSavedAddress(saved)
      setShowAddForm(false)
      setEditingId(null)
      closeLocationModal()
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not save address.')
      setStatusMsg({ type: 'error', text: parsed.message })
      setFormErrors(parsed.fieldErrors)
    } finally {
      setIsSaving(false)
    }
  }

  async function handleSetDefault(addr) {
    try {
      const updated = await addressService.setDefaultAddress(addr.id)
      await refreshAddresses()
      selectSavedAddress(updated)
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not set default address.')
      setStatusMsg({ type: 'error', text: parsed.message })
    }
  }

  async function handleDeleteAddress(id) {
    try {
      await addressService.deleteAddress(id)
      await refreshAddresses()
      if (selectedLocation?.addressId === id) {
        clearLocation()
      }
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not delete address.')
      setStatusMsg({ type: 'error', text: parsed.message })
    }
  }

  function handleManualSubmit(event) {
    event.preventDefault()
    if (!manualArea.trim() && !manualCity.trim()) return
    selectManualLocation({ area: manualArea, city: manualCity })
    closeLocationModal()
  }

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="location-modal-title"
      onClick={closeLocationModal}
    >
      <div className="modal-panel" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <span className="eyebrow">Delivery Location</span>
            <h2 id="location-modal-title">Where should we deliver?</h2>
          </div>
          <button
            type="button"
            className="modal-close-btn"
            onClick={closeLocationModal}
            aria-label="Close location selector"
          >
            &times;
          </button>
        </div>

        {statusMsg.text && (
          <div
            className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
            role="alert"
          >
            {statusMsg.text}
          </div>
        )}

        {!showAddForm ? (
          <div className="location-modal-body">
            <div className="location-search-box">
              <label htmlFor="location-search-input" className="sr-only">
                Search city or area
              </label>
              <input
                id="location-search-input"
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search active delivery areas or cities..."
              />
              {selectedLocation && (
                <button
                  type="button"
                  className="btn btn-outline btn-sm"
                  onClick={() => {
                    clearLocation()
                    closeLocationModal()
                  }}
                >
                  Show All Cities
                </button>
              )}
            </div>

            {filteredAreas.length > 0 && (
              <div className="location-section">
                <h3>Available Service Areas</h3>
                <div className="location-chips">
                  {filteredAreas.map((item) => (
                    <button
                      key={`${item.area}-${item.city}`}
                      type="button"
                      className="location-chip"
                      onClick={() => {
                        selectManualLocation({ area: item.area, city: item.city })
                        closeLocationModal()
                      }}
                    >
                      <strong>{item.area}</strong>
                      <span>{item.city}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}

            <form className="location-manual-form" onSubmit={handleManualSubmit}>
              <h3>Enter Location Manually</h3>
              <div className="form-row-2">
                <input
                  type="text"
                  value={manualArea}
                  onChange={(e) => setManualArea(e.target.value)}
                  placeholder="Area / Neighborhood (e.g. Indiranagar)"
                />
                <input
                  type="text"
                  value={manualCity}
                  onChange={(e) => setManualCity(e.target.value)}
                  placeholder="City (e.g. Bengaluru)"
                />
              </div>
              <button type="submit" className="btn btn-outline btn-sm">
                Apply Location Filter
              </button>
            </form>

            {isAuthenticated && (
              <div className="location-section">
                <div className="panel-title-row">
                  <h3>Saved Addresses</h3>
                  <button
                    type="button"
                    className="btn btn-primary btn-sm"
                    onClick={openNewAddressForm}
                  >
                    + Add Address
                  </button>
                </div>

                {isLoadingAddresses ? (
                  <p className="muted-text">Loading your saved addresses...</p>
                ) : savedAddresses.length === 0 ? (
                  <p className="muted-text">
                    No saved addresses yet. Add your Home or Work address for faster ordering.
                  </p>
                ) : (
                  <div className="saved-address-list">
                    {savedAddresses.map((addr) => {
                      const isSelected = selectedLocation?.addressId === addr.id
                      return (
                        <div
                          key={addr.id}
                          className={`saved-address-card ${isSelected ? 'selected' : ''}`}
                        >
                          <div className="saved-address-top">
                            <span className="role-badge">{addr.label}</span>
                            {addr.is_default && (
                              <span className="status-pill active">Default</span>
                            )}
                          </div>
                          <p className="saved-address-name">
                            {addr.full_name} &bull; {addr.phone}
                          </p>
                          <p className="saved-address-text">{addr.formatted_address}</p>
                          <div className="saved-address-actions">
                            <button
                              type="button"
                              className="btn btn-primary btn-sm"
                              onClick={() => {
                                selectSavedAddress(addr)
                                closeLocationModal()
                              }}
                            >
                              Deliver Here
                            </button>
                            {!addr.is_default && (
                              <button
                                type="button"
                                className="btn btn-outline btn-sm"
                                onClick={() => handleSetDefault(addr)}
                              >
                                Set Default
                              </button>
                            )}
                            <button
                              type="button"
                              className="btn btn-outline btn-sm"
                              onClick={() => openEditAddressForm(addr)}
                            >
                              Edit
                            </button>
                            <button
                              type="button"
                              className="btn btn-outline btn-sm"
                              onClick={() => handleDeleteAddress(addr.id)}
                            >
                              Delete
                            </button>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                )}
              </div>
            )}
          </div>
        ) : (
          <form className="auth-form" onSubmit={handleSaveAddress} noValidate>
            <div className="form-row-2">
              <div className="form-field">
                <label htmlFor="addr-label">Address Label</label>
                <select
                  id="addr-label"
                  name="label"
                  value={addressForm.label}
                  onChange={handleAddressChange}
                >
                  <option value="HOME">Home</option>
                  <option value="WORK">Work</option>
                  <option value="OTHER">Other</option>
                </select>
              </div>
              <FormField
                id="addr-phone"
                name="phone"
                label="Contact Phone"
                type="tel"
                value={addressForm.phone}
                onChange={handleAddressChange}
                required
                error={formErrors.phone}
              />
            </div>

            <FormField
              id="addr-full-name"
              name="full_name"
              label="Full Name"
              value={addressForm.full_name}
              onChange={handleAddressChange}
              required
              error={formErrors.full_name}
            />

            <div className="form-row-2">
              <FormField
                id="addr-house"
                name="house_number"
                label="Flat / House No."
                value={addressForm.house_number}
                onChange={handleAddressChange}
                required
                error={formErrors.house_number}
              />
              <FormField
                id="addr-street"
                name="street"
                label="Street / Building"
                value={addressForm.street}
                onChange={handleAddressChange}
                required
                error={formErrors.street}
              />
            </div>

            <div className="form-row-2">
              <FormField
                id="addr-area"
                name="area"
                label="Area / Locality"
                value={addressForm.area}
                onChange={handleAddressChange}
                required
                error={formErrors.area}
              />
              <FormField
                id="addr-city"
                name="city"
                label="City"
                value={addressForm.city}
                onChange={handleAddressChange}
                required
                error={formErrors.city}
              />
            </div>

            <div className="form-row-2">
              <FormField
                id="addr-state"
                name="state"
                label="State"
                value={addressForm.state}
                onChange={handleAddressChange}
                required
                error={formErrors.state}
              />
              <FormField
                id="addr-postal"
                name="postal_code"
                label="Postal Code"
                value={addressForm.postal_code}
                onChange={handleAddressChange}
                required
                error={formErrors.postal_code}
              />
            </div>

            <FormField
              id="addr-instructions"
              name="delivery_instructions"
              label="Delivery Instructions (Optional)"
              value={addressForm.delivery_instructions}
              onChange={handleAddressChange}
              placeholder="e.g. Leave at reception or ring bell twice"
              error={formErrors.delivery_instructions}
            />

            <label className="checkbox-row">
              <input
                type="checkbox"
                name="is_default"
                checked={addressForm.is_default}
                onChange={handleAddressChange}
              />
              <span>Set as my default delivery address</span>
            </label>

            <div className="hero-actions">
              <button type="submit" className="btn btn-primary" disabled={isSaving}>
                {isSaving ? 'Saving Address...' : editingId ? 'Update Address' : 'Save Address'}
              </button>
              <button
                type="button"
                className="btn btn-outline"
                onClick={() => {
                  setShowAddForm(false)
                  setEditingId(null)
                }}
              >
                Cancel
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  )
}
