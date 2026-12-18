import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { ProductCard } from '../components/ProductCard'
import { ProductDetailModal } from '../components/ProductDetailModal'
import { useLocationSelector } from '../hooks/useLocationSelector'
import { menuService } from '../services/menuService'
import { extractApiErrors } from '../utils/authStorage'

export function MenuExplorePage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const { selectedLocation, openLocationModal, clearLocation } = useLocationSelector()

  const [categories, setCategories] = useState([])
  const [searchInput, setSearchInput] = useState(searchParams.get('search') || '')
  const [debouncedSearch, setDebouncedSearch] = useState(searchParams.get('search') || '')
  const [selectedCategory, setSelectedCategory] = useState(searchParams.get('category') || '')
  const [dietaryType, setDietaryType] = useState(searchParams.get('dietary_type') || '')
  const [bestsellerOnly, setBestsellerOnly] = useState(
    searchParams.get('is_bestseller') === 'true',
  )
  const [ordering, setOrdering] = useState(searchParams.get('ordering') || '')

  const [products, setProducts] = useState([])
  const [totalCount, setTotalCount] = useState(0)
  const [isLoading, setIsLoading] = useState(true)
  const [errorMessage, setErrorMessage] = useState('')
  const [selectedProduct, setSelectedProduct] = useState(null)

  useEffect(() => {
    menuService.listCategories().then(setCategories).catch(() => {})
  }, [])

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(searchInput.trim())
    }, 300)
    return () => clearTimeout(timer)
  }, [searchInput])

  const loadProducts = useCallback(async () => {
    setIsLoading(true)
    setErrorMessage('')
    try {
      const data = await menuService.listProducts({
        search: debouncedSearch,
        category: selectedCategory,
        city: selectedLocation?.city || '',
        dietary_type: dietaryType,
        is_bestseller: bestsellerOnly ? 'true' : '',
        is_available: 'true',
        ordering,
        page_size: 24,
      })
      const list = Array.isArray(data) ? data : data.results || []
      setProducts(list)
      setTotalCount(typeof data.count === 'number' ? data.count : list.length)
    } catch (error) {
      const parsed = extractApiErrors(error, 'Failed to load dishes.')
      setErrorMessage(parsed.message)
    } finally {
      setIsLoading(false)
    }
  }, [
    debouncedSearch,
    selectedCategory,
    selectedLocation,
    dietaryType,
    bestsellerOnly,
    ordering,
  ])

  useEffect(() => {
    loadProducts()
  }, [loadProducts])

  useEffect(() => {
    const next = {}
    if (debouncedSearch) next.search = debouncedSearch
    if (selectedCategory) next.category = selectedCategory
    if (dietaryType) next.dietary_type = dietaryType
    if (bestsellerOnly) next.is_bestseller = 'true'
    if (ordering) next.ordering = ordering
    setSearchParams(next, { replace: true })
  }, [
    debouncedSearch,
    selectedCategory,
    dietaryType,
    bestsellerOnly,
    ordering,
    setSearchParams,
  ])

  function clearFilters() {
    setSearchInput('')
    setDebouncedSearch('')
    setSelectedCategory('')
    setDietaryType('')
    setBestsellerOnly(false)
    setOrdering('')
  }

  return (
    <div className="dashboard-page">
      <div className="page-header">
        <div>
          <span className="eyebrow">Explore Dishes</span>
          <h1>
            {selectedLocation?.city
              ? `Dishes in ${selectedLocation.city}`
              : 'Browse Food & Menu Items'}
          </h1>
          <p>{totalCount} available dishes matching your filters.</p>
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

      <section className="panel-card">
        <div className="filter-controls">
          <input
            type="search"
            className="filter-search-input"
            value={searchInput}
            onChange={(e) => setSearchInput(e.target.value)}
            placeholder="Search dishes, ingredients, or restaurants..."
            aria-label="Search dishes"
          />

          <select
            value={selectedCategory}
            onChange={(e) => setSelectedCategory(e.target.value)}
            aria-label="Filter by category"
          >
            <option value="">All Categories</option>
            {categories.map((cat) => (
              <option key={cat.id} value={cat.slug}>
                {cat.name}
              </option>
            ))}
          </select>

          <select
            value={dietaryType}
            onChange={(e) => setDietaryType(e.target.value)}
            aria-label="Filter by dietary type"
          >
            <option value="">All Dietary</option>
            <option value="VEG">Vegetarian</option>
            <option value="NON_VEG">Non-Vegetarian</option>
            <option value="EGGETARIAN">Eggetarian</option>
            <option value="VEGAN">Vegan</option>
          </select>

          <select
            value={ordering}
            onChange={(e) => setOrdering(e.target.value)}
            aria-label="Sort dishes"
          >
            <option value="">Sort: Bestsellers</option>
            <option value="price_low">Price: Low to High</option>
            <option value="price_high">Price: High to Low</option>
            <option value="newest">Newest</option>
          </select>

          <label className="checkbox-pill">
            <input
              type="checkbox"
              checked={bestsellerOnly}
              onChange={(e) => setBestsellerOnly(e.target.checked)}
            />
            <span>Bestsellers</span>
          </label>

          {(searchInput || selectedCategory || dietaryType || bestsellerOnly || ordering) && (
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={clearFilters}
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
          <p>Loading dishes...</p>
        </div>
      ) : products.length === 0 ? (
        <div className="panel-card empty-state-card">
          <h3>No dishes found</h3>
          <p className="muted-text">
            Try clearing some filters or switching to all cities.
          </p>
          <button type="button" className="btn btn-outline" onClick={clearFilters}>
            Reset Filters
          </button>
        </div>
      ) : (
        <div className="products-grid">
          {products.map((dish) => (
            <ProductCard
              key={dish.id}
              product={dish}
              showRestaurant
              onSelect={setSelectedProduct}
            />
          ))}
        </div>
      )}

      <ProductDetailModal
        product={selectedProduct}
        onClose={() => setSelectedProduct(null)}
      />
    </div>
  )
}
