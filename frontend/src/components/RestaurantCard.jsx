import { Link } from 'react-router-dom'
import { resolveMediaUrl } from '../services/api'

export function RestaurantCard({ restaurant }) {
  const ratingValue = Number(restaurant.rating || 0)
  const hasRatings = restaurant.total_ratings > 0
  const coverSrc = resolveMediaUrl(restaurant.cover_image || restaurant.logo)

  return (
    <Link to={`/restaurants/${restaurant.slug}`} className="restaurant-card">
      <div className="restaurant-card-media">
        {coverSrc ? (
          <img src={coverSrc} alt={restaurant.name} loading="lazy" />
        ) : (
          <div className="restaurant-media-fallback" aria-hidden="true">
            <span>{restaurant.name.slice(0, 2).toUpperCase()}</span>
          </div>
        )}
        <div className="restaurant-media-overlay">
          <span className={`open-pill ${restaurant.is_open ? 'is-open' : 'is-closed'}`}>
            {restaurant.is_open ? 'Open Now' : 'Closed'}
          </span>
          {restaurant.is_featured && (
            <span className="featured-pill">Featured</span>
          )}
        </div>
      </div>

      <div className="restaurant-card-body">
        <div className="restaurant-card-top">
          <h3>{restaurant.name}</h3>
          <span className="rating-pill">
            &#9733; {hasRatings ? ratingValue.toFixed(1) : 'New'}
          </span>
        </div>

        <p className="restaurant-meta-line">
          <span>{restaurant.estimated_delivery_minutes} mins</span>
          <span>&bull;</span>
          <span>&#8377;{restaurant.average_cost_for_two} for two</span>
        </p>

        <p className="restaurant-cuisines">{restaurant.cuisine_types}</p>

        <p className="restaurant-location-line">
          {restaurant.area}, {restaurant.city}
        </p>
      </div>
    </Link>
  )
}
