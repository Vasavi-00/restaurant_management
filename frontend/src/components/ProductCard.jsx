import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { useCart } from '../hooks/useCart'
import { resolveMediaUrl } from '../services/api'
import { extractApiErrors, ROLES } from '../utils/authStorage'

const DIET_LABELS = {
  VEG: 'Veg',
  NON_VEG: 'Non-Veg',
  EGGETARIAN: 'Egg',
  VEGAN: 'Vegan',
}

export function DietaryDot({ type }) {
  const isVeg = type === 'VEG' || type === 'VEGAN'
  const variant = isVeg ? 'veg' : type === 'EGGETARIAN' ? 'egg' : 'non-veg'
  return (
    <span
      className={`diet-dot ${variant}`}
      title={DIET_LABELS[type] || type}
      aria-label={DIET_LABELS[type] || type}
    >
      <span />
    </span>
  )
}

export function ProductCard({
  product,
  showRestaurant = false,
  onSelect,
  isFavorited = false,
  onToggleFavorite,
}) {
  const { isAuthenticated, role } = useAuth()
  const { itemQuantitiesByProductId, addItem, updateItemQuantity } = useCart()
  const navigate = useNavigate()
  const [cartBusy, setCartBusy] = useState(false)
  const [inlineErr, setInlineErr] = useState('')

  const cartEntry = itemQuantitiesByProductId[product.id]
  const qtyInCart = cartEntry?.quantity || 0

  const hasDiscount =
    product.discounted_price !== null &&
    product.discounted_price !== undefined &&
    Number(product.discounted_price) < Number(product.price)

  async function handleAdd(e) {
    e.stopPropagation()
    setInlineErr('')
    if (!isAuthenticated) {
      navigate('/login')
      return
    }
    if (role !== ROLES.CUSTOMER) {
      setInlineErr('Switch to a Customer account to order.')
      return
    }
    setCartBusy(true)
    try {
      await addItem(product.id, 1)
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not add item.')
      setInlineErr(parsed.message)
    } finally {
      setCartBusy(false)
    }
  }

  async function handleChangeQty(e, delta) {
    e.stopPropagation()
    if (!cartEntry) return
    setCartBusy(true)
    setInlineErr('')
    try {
      await updateItemQuantity(cartEntry.itemId, cartEntry.quantity + delta)
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not update cart.')
      setInlineErr(parsed.message)
    } finally {
      setCartBusy(false)
    }
  }

  return (
    <article
      className={`product-card ${!product.is_available ? 'is-unavailable' : ''}`}
      onClick={() => onSelect?.(product)}
    >
      <div className="product-card-info">
        <div className="product-badges-row">
          <DietaryDot type={product.dietary_type} />
          {product.is_bestseller && (
            <span className="bestseller-tag">&#9733; Bestseller</span>
          )}
          {!product.is_available && (
            <span className="status-pill inactive">Unavailable</span>
          )}
          {onToggleFavorite && (
            <button
              type="button"
              className={`fav-icon-btn ${isFavorited ? 'is-fav' : ''}`}
              onClick={(e) => {
                e.stopPropagation()
                onToggleFavorite(product.id)
              }}
              aria-label={isFavorited ? 'Remove from favorites' : 'Save to favorites'}
              title={isFavorited ? 'Saved in favorites' : 'Save dish'}
            >
              {isFavorited ? '♥' : '♡'}
            </button>
          )}
        </div>

        <h3 className="product-title">{product.name}</h3>

        <div className="product-price-row">
          <strong className="product-effective-price">
            &#8377;{Number(product.effective_price).toFixed(0)}
          </strong>
          {hasDiscount && (
            <>
              <span className="product-mrp">
                &#8377;{Number(product.price).toFixed(0)}
              </span>
              {product.discount_percentage > 0 && (
                <span className="discount-tag">
                  {product.discount_percentage}% OFF
                </span>
              )}
            </>
          )}
        </div>

        {showRestaurant && product.restaurant_name && (
          <p className="product-restaurant-link">
            <Link
              to={`/restaurants/${product.restaurant_slug}`}
              onClick={(e) => e.stopPropagation()}
            >
              {product.restaurant_name} &bull; {product.restaurant_area}
            </Link>
          </p>
        )}

        {product.description && (
          <p className="product-desc">{product.description}</p>
        )}

        {inlineErr && <p className="field-error">{inlineErr}</p>}
      </div>

      <div className="product-card-media">
        {product.image ? (
          <img src={resolveMediaUrl(product.image)} alt={product.name} loading="lazy" />
        ) : (
          <div className="product-media-fallback" aria-hidden="true">
            {product.name.slice(0, 2).toUpperCase()}
          </div>
        )}

        {!product.is_available ? (
          <button type="button" className="btn btn-outline btn-sm product-inspect-btn" disabled>
            Unavailable
          </button>
        ) : qtyInCart > 0 ? (
          <div className="qty-stepper" onClick={(e) => e.stopPropagation()}>
            <button
              type="button"
              disabled={cartBusy}
              onClick={(e) => handleChangeQty(e, -1)}
              aria-label="Decrease quantity"
            >
              &minus;
            </button>
            <span>{qtyInCart}</span>
            <button
              type="button"
              disabled={cartBusy}
              onClick={(e) => handleChangeQty(e, 1)}
              aria-label="Increase quantity"
            >
              +
            </button>
          </div>
        ) : (
          <button
            type="button"
            className="btn btn-primary btn-sm product-inspect-btn"
            disabled={cartBusy}
            onClick={handleAdd}
          >
            {cartBusy ? '...' : '+ Add'}
          </button>
        )}
      </div>
    </article>
  )
}
