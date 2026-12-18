import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { ProductCard } from '../components/ProductCard'
import { ProductDetailModal } from '../components/ProductDetailModal'
import { RestaurantCard } from '../components/RestaurantCard'
import { useAuth } from '../hooks/useAuth'
import { useLocationSelector } from '../hooks/useLocationSelector'
import { resolveMediaUrl } from '../services/api'
import { cartService } from '../services/cartService'
import { menuService } from '../services/menuService'
import { restaurantService } from '../services/restaurantService'
import { getDashboardPath, ROLE_LABELS, ROLES } from '../utils/authStorage'

export function HomePage() {
  const { isAuthenticated, user, role } = useAuth()
  const { selectedLocation, openLocationModal } = useLocationSelector()
  const navigate = useNavigate()

  const [searchTerm, setSearchTerm] = useState('')
  const [categories, setCategories] = useState([])
  const [restaurants, setRestaurants] = useState([])
  const [topRatedRestaurants, setTopRatedRestaurants] = useState([])
  const [bestsellers, setBestsellers] = useState([])
  const [coupons, setCoupons] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [selectedProduct, setSelectedProduct] = useState(null)

  useEffect(() => {
    let active = true
    async function loadHomeData() {
      setIsLoading(true)
      try {
        const [catsData, restData, topRatedData, dishData, couponData] = await Promise.all([
          menuService.listCategories(),
          restaurantService.listRestaurants({
            city: selectedLocation?.city || '',
            area: selectedLocation?.area || '',
            page_size: 6,
          }),
          restaurantService.listRestaurants({
            city: selectedLocation?.city || '',
            ordering: 'rating',
            page_size: 3,
          }),
          menuService.listProducts({
            city: selectedLocation?.city || '',
            is_bestseller: 'true',
            is_available: 'true',
            page_size: 6,
          }),
          cartService.listCoupons(),
        ])
        if (active) {
          setCategories(catsData)
          setRestaurants(Array.isArray(restData) ? restData : restData.results || [])
          setTopRatedRestaurants(
            Array.isArray(topRatedData) ? topRatedData : topRatedData.results || [],
          )
          setBestsellers(Array.isArray(dishData) ? dishData : dishData.results || [])
          setCoupons(couponData)
        }
      } catch {
        if (active) {
          setRestaurants([])
          setTopRatedRestaurants([])
          setBestsellers([])
          setCoupons([])
        }
      } finally {
        if (active) setIsLoading(false)
      }
    }
    loadHomeData()
    return () => {
      active = false
    }
  }, [selectedLocation])

  function handleSearchSubmit(event) {
    event.preventDefault()
    const query = searchTerm.trim()
    navigate(query ? `/menu?search=${encodeURIComponent(query)}` : '/menu')
  }

  return (
    <div className="home-page">
      <section className="hero-banner zestora-hero">
        <div className="hero-content">
          <span className="eyebrow">Your Food Delivery Platform &bull; Fresh &amp; Fast</span>
          <h1>Discover great food, partner kitchens &amp; fast local delivery.</h1>
          <p className="hero-subtitle">
            Select your delivery location, explore approved restaurants near you,
            order freshly prepared dishes, and track every step live.
          </p>

          <form className="hero-search-bar" onSubmit={handleSearchSubmit}>
            <button
              type="button"
              className="hero-location-btn"
              onClick={openLocationModal}
            >
              <span>&#9679;</span>
              <span>
                {selectedLocation?.formatted || 'Set Delivery Location'}
              </span>
            </button>
            <input
              type="search"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search for biryani, pizza, dosa, or restaurants..."
              aria-label="Search dishes and restaurants"
            />
            <button type="submit" className="btn btn-primary">
              Search Food
            </button>
          </form>

          <div className="hero-actions">
            {isAuthenticated && user ? (
              <>
                <Link to={getDashboardPath(user)} className="btn btn-primary">
                  Open {ROLE_LABELS[role] || 'My'} Portal
                </Link>
                <Link to="/restaurants" className="btn btn-outline">
                  Browse Restaurants
                </Link>
                <Link to="/orders" className="btn btn-outline">
                  My Orders
                </Link>
              </>
            ) : (
              <>
                <Link to="/restaurants" className="btn btn-primary">
                  Explore Restaurants
                </Link>
                <Link to="/register?role=partner" className="btn btn-outline">
                  Partner With Us
                </Link>
                <Link to="/register?role=delivery" className="btn btn-outline">
                  Deliver With Us
                </Link>
              </>
            )}
          </div>
        </div>
      </section>

      {coupons.length > 0 && (
        <section className="home-section" id="offers">
          <div>
            <h2>Special Offers &amp; Promo Codes</h2>
            <p className="panel-subtitle">
              Apply these active offers directly inside your shopping cart.
            </p>
          </div>
          <div className="offers-banner-grid">
            {coupons.map((coupon) => (
              <div key={coupon.id} className="offer-banner-card">
                <span className="role-badge">{coupon.code}</span>
                <h3>{coupon.title}</h3>
                <p>{coupon.description}</p>
                <small>Min order ₹{coupon.min_order_amount}</small>
              </div>
            ))}
          </div>
        </section>
      )}

      {categories.length > 0 && (
        <section className="home-section">
          <div className="panel-title-row">
            <div>
              <h2>What&apos;s on your mind?</h2>
              <p className="panel-subtitle">
                Explore live food categories served by approved partner restaurants.
              </p>
            </div>
            <Link to="/menu" className="btn btn-outline btn-sm">
              Browse Full Menu &rarr;
            </Link>
          </div>

          <div className="category-carousel" role="list">
            {categories.map((cat) => (
              <Link
                key={cat.id}
                to={`/menu?category=${cat.slug}`}
                className="category-tile"
                role="listitem"
              >
                <div className="category-tile-img">
                  {cat.image ? (
                    <img src={resolveMediaUrl(cat.image)} alt={cat.name} loading="lazy" />
                  ) : (
                    <span>{cat.name.slice(0, 2).toUpperCase()}</span>
                  )}
                </div>
                <strong>{cat.name}</strong>
                {cat.product_count > 0 && <small>{cat.product_count} dishes</small>}
              </Link>
            ))}
          </div>
        </section>
      )}

      <section className="home-section">
        <div className="panel-title-row">
          <div>
            <h2>
              {selectedLocation?.city
                ? `Restaurants Near ${selectedLocation.formatted}`
                : 'Popular Partner Restaurants'}
            </h2>
            <p className="panel-subtitle">
              Only approved, active restaurants serving your selected location.
            </p>
          </div>
          <Link to="/restaurants" className="btn btn-outline btn-sm">
            View All &rarr;
          </Link>
        </div>

        {isLoading ? (
          <p className="muted-text">Loading restaurants...</p>
        ) : restaurants.length === 0 ? (
          <div className="panel-card empty-state-card">
            <h3>No partner restaurants found for this location</h3>
            <p className="muted-text">
              {selectedLocation
                ? `No approved restaurants currently serve ${selectedLocation.formatted}.`
                : 'Register as a Restaurant Partner or add restaurants in the Platform Admin Portal.'}
            </p>
            <div className="hero-actions">
              {selectedLocation && (
                <button
                  type="button"
                  className="btn btn-outline"
                  onClick={openLocationModal}
                >
                  Change Location
                </button>
              )}
              {(role === ROLES.ADMIN || role === ROLES.RESTAURANT) && (
                <Link to={getDashboardPath(user)} className="btn btn-primary">
                  Manage Restaurants
                </Link>
              )}
            </div>
          </div>
        ) : (
          <div className="restaurants-grid">
            {restaurants.map((restaurant) => (
              <RestaurantCard key={restaurant.id} restaurant={restaurant} />
            ))}
          </div>
        )}
      </section>

      {topRatedRestaurants.length > 0 && (
        <section className="home-section">
          <div className="panel-title-row">
            <div>
              <h2>Top-Rated Restaurants</h2>
              <p className="panel-subtitle">Highest customer-rated kitchens in your area.</p>
            </div>
            <Link to="/restaurants?ordering=rating" className="btn btn-outline btn-sm">
              See Top Rated &rarr;
            </Link>
          </div>
          <div className="restaurants-grid">
            {topRatedRestaurants.map((restaurant) => (
              <RestaurantCard key={`top-${restaurant.id}`} restaurant={restaurant} />
            ))}
          </div>
        </section>
      )}

      {bestsellers.length > 0 && (
        <section className="home-section">
          <div className="panel-title-row">
            <div>
              <h2>Recommended &amp; Bestseller Dishes</h2>
              <p className="panel-subtitle">
                Customer-favorite dishes from active partner kitchens.
              </p>
            </div>
            <Link to="/menu?is_bestseller=true" className="btn btn-outline btn-sm">
              All Bestsellers &rarr;
            </Link>
          </div>

          <div className="products-grid">
            {bestsellers.map((dish) => (
              <ProductCard
                key={dish.id}
                product={dish}
                showRestaurant
                onSelect={setSelectedProduct}
              />
            ))}
          </div>
        </section>
      )}

      <section className="home-section">
        <div>
          <h2>Four Dedicated Platform Portals</h2>
          <p className="panel-subtitle">
            Role-protected workflows powered by Django REST Framework &amp; PostgreSQL.
          </p>
        </div>

        <div className="portals-grid" aria-label="Platform portals">
          <article className="info-card portal-card">
            <span className="role-badge" data-role="CUSTOMER">Customer Portal</span>
            <h3>Browse, Order &amp; Track</h3>
            <p>
              Browse restaurants, save delivery addresses, order food, pay, and
              track deliveries in real time.
            </p>
            <Link
              to={role === ROLES.CUSTOMER ? '/customer' : '/register'}
              className="portal-link"
            >
              {role === ROLES.CUSTOMER ? 'Open Customer Portal →' : 'Register as Customer →'}
            </Link>
          </article>

          <article className="info-card portal-card">
            <span className="role-badge" data-role="RESTAURANT">Restaurant Partner Portal</span>
            <h3>Kitchen &amp; Sales Control</h3>
            <p>
              Register your restaurant, manage menu items, accept incoming
              orders, and monitor sales performance.
            </p>
            <Link
              to={role === ROLES.RESTAURANT ? '/partner' : '/register?role=partner'}
              className="portal-link"
            >
              {role === ROLES.RESTAURANT
                ? 'Open Partner Portal →'
                : 'Register Your Restaurant →'}
            </Link>
          </article>

          <article className="info-card portal-card">
            <span className="role-badge" data-role="DELIVERY">Delivery Partner Portal</span>
            <h3>Go Online &amp; Deliver</h3>
            <p>
              Register with your vehicle, go online/offline, receive tasks, pick
              up orders, and complete deliveries.
            </p>
            <Link
              to={role === ROLES.DELIVERY ? '/delivery' : '/delivery/login'}
              className="portal-link"
            >
              {role === ROLES.DELIVERY
                ? 'Open Delivery Portal →'
                : 'Delivery Partner Sign In →'}
            </Link>
          </article>

          <article className="info-card portal-card">
            <span className="role-badge" data-role="ADMIN">Platform Admin Portal</span>
            <h3>Marketplace Governance</h3>
            <p>
              Manage customers, approve restaurants, verify delivery partners,
              and control orders, commissions, and payments.
            </p>
            <Link
              to={role === ROLES.ADMIN ? '/admin' : '/admin/login'}
              className="portal-link"
            >
              {role === ROLES.ADMIN ? 'Open Admin Portal →' : 'Admin Sign In →'}
            </Link>
          </article>
        </div>
      </section>

      <ProductDetailModal
        product={selectedProduct}
        onClose={() => setSelectedProduct(null)}
      />
    </div>
  )
}
