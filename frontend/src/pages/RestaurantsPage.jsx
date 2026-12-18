import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { RestaurantCard } from '../components/RestaurantCard'
import { useLocationSelector } from '../hooks/useLocationSelector'
import { restaurantService } from '../services/restaurantService'
import { extractApiErrors } from '../utils/authStorage'

export function RestaurantsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const { selectedLocation, serviceLocations, openLocationModal, clearLocation } =
    useLocationSelector()

  const [searchInput, setSearchInput] = useState(searchParams.get('search') || '')
  const [debouncedSearch, setDebouncedSearch] = useState(searchParams.get('search') || '')
  const [selectedCuisine, setSelectedCuisine] = useState(searchParams.get('cuisine') || '')
  const [openOnly, setOpenOnly] = useState(searchParams.get('is_open') === 'true')
  const [ordering, setOrdering] = useState(searchParams.get('ordering') || '')

  const [restaurants, setRestaurants] = useState([])
  const [totalCount, setTotalCount] = useState(0)
  const [isLoading, setIsLoading] = useState(true)
  const [errorMessage, setErrorMessage] = useState('')

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(searchInput.trim())
    }, 300)
    return () => clearTimeout(timer)
  }, [searchInput])

  const fetchRestaurants = useCallback(async () => {
    setIsLoading(true)
    setErrorMessage('')
    try {
      const data = await restaurantService.listRestaurants({
        search: debouncedSearch,
        city: selectedLocation?.city || '',
        area: selectedLocation?.area || '',
        cuisine: selectedCuisine,
        is_open: openOnly ? 'true' : '',
        ordering,
      })
      const results = Array.isArray(data) ? data : data.results || []
      setRestaurants(results)
      setTotalCount(typeof data.count === 'number' ? data.count : results.length)
    } catch (error) {
      const parsed = extractApiErrors(error, 'Failed to load restaurants.')
      setErrorMessage(parsed.message)
    } finally {
      setIsLoading(false)
    }
  }, [debouncedSearch, selectedLocation, selectedCuisine, openOnly, ordering])

  useEffect(() => {
    fetchRestaurants()
  }, [fetchRestaurants])

  useEffect(() => {
    const nextParams = {}
    if (debouncedSearch) nextParams.search = debouncedSearch
    if (selectedCuisine) nextParams.cuisine = selectedCuisine
    if (openOnly) nextParams.is_open = 'true'
    if (ordering) nextParams.ordering = ordering
    setSearchParams(nextParams, { replace: true })
  }, [debouncedSearch, selectedCuisine, openOnly, ordering, setSearchParams])

  function resetAllFilters() {
    setSearchInput('')
    setDebouncedSearch('')
    setSelectedCuisine('')
    setOpenOnly(false)
    setOrdering('')
  }

  return (
    <div className="dashboard-page">
      <div className="page-header">
        <div>
          <span className="eyebrow">Restaurant Discovery</span>
          <h1>
            {selectedLocation?.city
              ? `Restaurants in ${selectedLocation.formatted}`
              : 'All Partner Restaurants'}
          </h1>
          <p>
            {totalCount} {totalCount === 1 ? 'restaurant' : 'restaurants'} matching your selection.
          </p>
        </div>

        <div className="hero-actions">
          <button
            type="button"
            className="btn btn-outline btn-sm"
            onClick={openLocationModal}
          >
            {selectedLocation ? 'Change Location' : 'Select Location'}
          </button>
          {selectedLocation && (
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={clearLocation}
            >
              Show All Cities
            </button>
          )}
        </div>
      </div>

      <section className="filter-bar panel-card">
        <div className="filter-controls">
          <input
            type="search"
            className="filter-search-input"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="Search by restaurant name, cuisine, or area..."
            aria-label="Search restaurants"
          />

          <select
            value={selectedCuisine}
            onChange={(e) => setSelectedCuisine(e.target.value)}
            aria-label="Filter by cuisine"
          >
            <option value="">All Cuisines</option>
            {serviceLocations.cuisines.map((cuisine) => (
              <option key={cuisine} value={cuisine}>
                {cuisine}
              </option>
            ))}
          </select>

          <select
            value={ordering}
            onChange={(e) => setOrdering(e.target.value)}
            aria-label="Sort restaurants"
          >
            <option value="">Sort: Featured</option>
            <option value="rating">Highest Rated</option>
            <option value="delivery_time">Fastest Delivery</option>
            <option value="cost_low">Cost: Low to High</option>
            <option value="cost_high">Cost: High to Low</option>
          </select>

          <label className="checkbox-pill">
            <input
              type="checkbox"
              checked={openOnly}
              onChange={(e) => setOpenOnly(e.target.checked)}
            />
            <span>Open Now</span>
          </label>

          {(searchInput || selectedCuisine || openOnly || ordering) && (
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={resetAllFilters}
            >
              Clear
            </button>
          )}
        </div>
      </section>

      {errorMessage && (
        <div className="alert alert-error" role="alert">
          {errorMessage}
        </div>
      )}

      {isLoading ? (
        <div className="page-loader">
          <div className="spinner" />
          <p>Finding restaurants...</p>
        </div>
      ) : restaurants.length === 0 ? (
        <div className="panel-card empty-state-card">
          <h3>No restaurants found</h3>
          <p className="muted-text">
            {selectedLocation
              ? `No active restaurants matched in ${selectedLocation.formatted}. Try clearing filters or viewing all cities.`
              : 'No active restaurants have been added yet. Restaurant Admins can add restaurants from the Admin Dashboard.'}
          </p>
          <div className="hero-actions">
            {selectedLocation && (
              <button type="button" className="btn btn-primary" onClick={clearLocation}>
                View All Locations
              </button>
            )}
            <button type="button" className="btn btn-outline" onClick={resetAllFilters}>
              Reset Filters
            </button>
          </div>
        </div>
      ) : (
        <div className="restaurants-grid">
          {restaurants.map((restaurant) => (
            <RestaurantCard key={restaurant.id} restaurant={restaurant} />
          ))}
        </div>
      )}
    </div>
  )
}
