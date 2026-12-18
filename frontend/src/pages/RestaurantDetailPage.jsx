import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { ProductCard } from '../components/ProductCard'
import { ProductDetailModal } from '../components/ProductDetailModal'
import { useAuth } from '../hooks/useAuth'
import { useCart } from '../hooks/useCart'
import { resolveMediaUrl } from '../services/api'
import { menuService } from '../services/menuService'
import { orderService } from '../services/orderService'
import { restaurantService } from '../services/restaurantService'
import { extractApiErrors, ROLES } from '../utils/authStorage'

export function RestaurantDetailPage() {
  const { slug } = useParams()
  const { isAuthenticated, role } = useAuth()
  const { cart, totalItems } = useCart()

  const [restaurant, setRestaurant] = useState(null)
  const [products, setProducts] = useState([])
  const [reviews, setReviews] = useState([])
  const [isFavRestaurant, setIsFavRestaurant] = useState(false)
  const [favProductIds, setFavProductIds] = useState(new Set())

  const [isLoading, setIsLoading] = useState(true)
  const [errorMessage, setErrorMessage] = useState('')

  const [menuSearch, setMenuSearch] = useState('')
  const [dietFilter, setDietFilter] = useState('')
  const [activeCategory, setActiveCategory] = useState('ALL')
  const [selectedProduct, setSelectedProduct] = useState(null)

  useEffect(() => {
    let active = true
    async function loadDetail() {
      setIsLoading(true)
      setErrorMessage('')
      try {
        const [restData, prodData, reviewData] = await Promise.all([
          restaurantService.getRestaurantBySlug(slug),
          menuService.listProducts({
            restaurant: slug,
            is_available: 'true',
            page_size: 100,
          }),
          orderService.listRestaurantReviews(slug),
        ])
        if (active) {
          setRestaurant(restData)
          setProducts(Array.isArray(prodData) ? prodData : prodData.results || [])
          setReviews(reviewData)
        }
        if (active && isAuthenticated && role === ROLES.CUSTOMER) {
          const [favRests, favProds] = await Promise.all([
            orderService.listFavoriteRestaurants(),
            orderService.listFavoriteProducts(),
          ])
          if (active) {
            setIsFavRestaurant(favRests.some((r) => r.id === restData.id))
            setFavProductIds(new Set(favProds.map((p) => p.id)))
          }
        }
      } catch (error) {
        if (active) {
          const parsed = extractApiErrors(error, 'Could not load restaurant details.')
          setErrorMessage(parsed.message)
        }
      } finally {
        if (active) setIsLoading(false)
      }
    }
    loadDetail()
    return () => {
      active = false
    }
  }, [slug, isAuthenticated, role])

  async function handleToggleFavRestaurant() {
    if (!restaurant || role !== ROLES.CUSTOMER) return
    const res = await orderService.toggleFavoriteRestaurant(restaurant.id)
    setIsFavRestaurant(Boolean(res.favorited))
  }

  async function handleToggleFavProduct(productId) {
    if (role !== ROLES.CUSTOMER) return
    const res = await orderService.toggleFavoriteProduct(productId)
    setFavProductIds((prev) => {
      const next = new Set(prev)
      if (res.favorited) next.add(productId)
      else next.delete(productId)
      return next
    })
  }

  const filteredProducts = useMemo(() => {
    return products.filter((item) => {
      if (dietFilter === 'VEG' && item.dietary_type !== 'VEG' && item.dietary_type !== 'VEGAN') {
        return false
      }
      if (dietFilter === 'NON_VEG' && item.dietary_type !== 'NON_VEG') {
        return false
      }
      if (activeCategory !== 'ALL') {
        const catName = item.category_name || 'Other Dishes'
        if (catName !== activeCategory) return false
      }
      if (menuSearch.trim()) {
        const q = menuSearch.trim().toLowerCase()
        const haystack = `${item.name} ${item.description} ${item.ingredients}`.toLowerCase()
        if (!haystack.includes(q)) return false
      }
      return true
    })
  }, [products, dietFilter, activeCategory, menuSearch])

  const categoriesInMenu = useMemo(() => {
    const counts = new Map()
    products.forEach((p) => {
      const cat = p.category_name || 'Other Dishes'
      counts.set(cat, (counts.get(cat) || 0) + 1)
    })
    return Array.from(counts.entries())
  }, [products])

  const groupedProducts = useMemo(() => {
    const groups = new Map()
    filteredProducts.forEach((item) => {
      const cat = item.category_name || 'Other Dishes'
      if (!groups.has(cat)) groups.set(cat, [])
      groups.get(cat).push(item)
    })
    return Array.from(groups.entries())
  }, [filteredProducts])

  if (isLoading) {
    return (
      <div className="page-loader">
        <div className="spinner" />
        <p>Loading restaurant &amp; menu...</p>
      </div>
    )
  }

  if (errorMessage || !restaurant) {
    return (
      <div className="status-page">
        <div className="panel-card status-card">
          <span className="eyebrow">Restaurant Unavailable</span>
          <h1>Restaurant not found</h1>
          <p>{errorMessage || 'This restaurant is unavailable or inactive.'}</p>
          <div className="hero-actions">
            <Link to="/restaurants" className="btn btn-primary">
              Browse Restaurants
            </Link>
          </div>
        </div>
      </div>
    )
  }

  const ratingValue = Number(restaurant.rating || 0)

  return (
    <div className="dashboard-page">
      <div className="breadcrumb-row">
        <Link to="/restaurants">&larr; Back to all restaurants</Link>
      </div>

      <section className="restaurant-hero panel-card">
        {restaurant.cover_image && (
          <div className="restaurant-banner-image">
            <img src={resolveMediaUrl(restaurant.cover_image)} alt={`${restaurant.name} cover`} />
          </div>
        )}

        <div className="restaurant-hero-content">
          <div className="panel-title-row">
            <div className="restaurant-identity">
              {restaurant.logo ? (
                <img
                  src={resolveMediaUrl(restaurant.logo)}
                  alt={`${restaurant.name} logo`}
                  className="restaurant-logo-img"
                />
              ) : (
                <div className="restaurant-logo-fallback">
                  {restaurant.name.slice(0, 2).toUpperCase()}
                </div>
              )}
              <div>
                <div className="restaurant-badges-row">
                  <span className={`open-pill ${restaurant.is_open ? 'is-open' : 'is-closed'}`}>
                    {restaurant.is_open ? 'Open Now' : 'Currently Closed'}
                  </span>
                  {restaurant.is_delivery_available && (
                    <span className="role-badge">Delivery Available</span>
                  )}
                </div>
                <h1>{restaurant.name}</h1>
                {restaurant.tagline && <p className="restaurant-tagline">{restaurant.tagline}</p>}
                <p className="restaurant-cuisines">{restaurant.cuisine_types}</p>
                <p className="table-subtext">
                  {restaurant.address}, {restaurant.area}, {restaurant.city} &bull; Hours:{' '}
                  {restaurant.opening_time?.slice(0, 5)} &ndash; {restaurant.closing_time?.slice(0, 5)}
                </p>
              </div>
            </div>

            {isAuthenticated && role === ROLES.CUSTOMER && (
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={handleToggleFavRestaurant}
              >
                {isFavRestaurant ? '♥ Saved Restaurant' : '♡ Save Restaurant'}
              </button>
            )}
          </div>

          <div className="restaurant-stats-grid">
            <div className="stat-box">
              <span className="stat-label">Rating</span>
              <strong>
                &#9733; {restaurant.total_ratings > 0 ? ratingValue.toFixed(1) : 'New'}
              </strong>
              <small>{restaurant.total_ratings} reviews</small>
            </div>
            <div className="stat-box">
              <span className="stat-label">Delivery Time</span>
              <strong>{restaurant.estimated_delivery_minutes} mins</strong>
              <small>Estimated</small>
            </div>
            <div className="stat-box">
              <span className="stat-label">Cost for Two</span>
              <strong>&#8377;{restaurant.average_cost_for_two}</strong>
              <small>Min order &#8377;{restaurant.minimum_order_amount}</small>
            </div>
            <div className="stat-box">
              <span className="stat-label">Delivery Fee</span>
              <strong>
                {Number(restaurant.delivery_fee) === 0
                  ? 'Free'
                  : `₹${restaurant.delivery_fee}`}
              </strong>
              <small>Standard rate</small>
            </div>
          </div>
        </div>
      </section>

      <section className="panel-card">
        <div className="panel-title-row">
          <div>
            <h2>Menu ({products.length} available dishes)</h2>
            <p className="panel-subtitle">
              Add dishes directly to your cart or click a card for ingredients and details.
            </p>
          </div>
          {totalItems > 0 && (
            <Link to="/cart" className="btn btn-primary btn-sm">
              View Cart ({totalItems}) &bull; &#8377;{cart?.totals?.final_total}
            </Link>
          )}
        </div>

        <div className="filter-controls" style={{ marginBottom: '1rem' }}>
          <input
            type="search"
            className="filter-search-input"
            value={menuSearch}
            onChange={(e) => setMenuSearch(e.target.value)}
            placeholder="Search within this restaurant's menu..."
            aria-label="Search menu items"
          />

          <div className="tab-switcher" role="group" aria-label="Dietary filter">
            <button
              type="button"
              className={`tab-btn ${dietFilter === '' ? 'active' : ''}`}
              onClick={() => setDietFilter('')}
            >
              All
            </button>
            <button
              type="button"
              className={`tab-btn ${dietFilter === 'VEG' ? 'active' : ''}`}
              onClick={() => setDietFilter('VEG')}
            >
              Veg
            </button>
            <button
              type="button"
              className={`tab-btn ${dietFilter === 'NON_VEG' ? 'active' : ''}`}
              onClick={() => setDietFilter('NON_VEG')}
            >
              Non-Veg
            </button>
          </div>
        </div>

        {categoriesInMenu.length > 0 && (
          <div className="sticky-category-pills">
            <button
              type="button"
              className={`cat-pill ${activeCategory === 'ALL' ? 'active' : ''}`}
              onClick={() => setActiveCategory('ALL')}
            >
              All ({products.length})
            </button>
            {categoriesInMenu.map(([catName, count]) => (
              <button
                key={catName}
                type="button"
                className={`cat-pill ${activeCategory === catName ? 'active' : ''}`}
                onClick={() => setActiveCategory(catName)}
              >
                {catName} ({count})
              </button>
            ))}
          </div>
        )}

        {groupedProducts.length === 0 ? (
          <p className="muted-text" style={{ marginTop: '1rem' }}>
            No dishes match your filter right now.
          </p>
        ) : (
          <div className="menu-groups">
            {groupedProducts.map(([catName, items]) => (
              <div key={catName} className="menu-group-section">
                <h3 className="menu-group-title">
                  {catName} <span>({items.length})</span>
                </h3>
                <div className="products-grid">
                  {items.map((dish) => (
                    <ProductCard
                      key={dish.id}
                      product={dish}
                      onSelect={setSelectedProduct}
                      isFavorited={favProductIds.has(dish.id)}
                      onToggleFavorite={
                        isAuthenticated && role === ROLES.CUSTOMER
                          ? handleToggleFavProduct
                          : undefined
                      }
                    />
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="panel-card">
        <h2>Customer Reviews ({reviews.length})</h2>
        {reviews.length === 0 ? (
          <p className="muted-text" style={{ marginTop: '0.5rem' }}>
            No verified order reviews yet for {restaurant.name}.
          </p>
        ) : (
          <div className="saved-address-list" style={{ marginTop: '0.85rem' }}>
            {reviews.map((rev) => (
              <div key={rev.id} className="saved-address-card">
                <div className="panel-title-row">
                  <strong>{rev.customer_name}</strong>
                  <span className="rating-pill">&#9733; {rev.rating}.0</span>
                </div>
                {rev.comment && <p className="saved-address-text">{rev.comment}</p>}
                <small className="table-subtext">
                  Verified order &bull; {new Date(rev.created_at).toLocaleDateString()}
                </small>
              </div>
            ))}
          </div>
        )}
      </section>

      <ProductDetailModal
        product={selectedProduct}
        onClose={() => setSelectedProduct(null)}
      />
    </div>
  )
}
