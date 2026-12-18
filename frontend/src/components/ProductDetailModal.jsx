import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { useCart } from '../hooks/useCart'
import { resolveMediaUrl } from '../services/api'
import { extractApiErrors, ROLES } from '../utils/authStorage'
import { DietaryDot } from './ProductCard'

export function ProductDetailModal({ product, onClose }) {
  const { isAuthenticated, role } = useAuth()
  const { addItem } = useCart()
  const navigate = useNavigate()

  const [quantity, setQuantity] = useState(1)
  const [isAdding, setIsAdding] = useState(false)
  const [errMsg, setErrMsg] = useState('')

  if (!product) return null

  const hasDiscount =
    product.discounted_price !== null &&
    product.discounted_price !== undefined &&
    Number(product.discounted_price) < Number(product.price)

  async function handleAddToCart() {
    setErrMsg('')
    if (!isAuthenticated) {
      onClose()
      navigate('/login')
      return
    }
    if (role !== ROLES.CUSTOMER) {
      setErrMsg('Please sign in with a Customer account to place orders.')
      return
    }
    setIsAdding(true)
    try {
      const result = await addItem(product.id, quantity)
      if (result.ok) {
        onClose()
      }
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not add dish to cart.')
      setErrMsg(parsed.message)
    } finally {
      setIsAdding(false)
    }
  }

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="product-modal-title"
      onClick={onClose}
    >
      <div className="modal-panel product-detail-modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div className="product-badges-row">
            <DietaryDot type={product.dietary_type} />
            {product.category_name && (
              <span className="role-badge">{product.category_name}</span>
            )}
            {product.is_bestseller && (
              <span className="bestseller-tag">&#9733; Bestseller</span>
            )}
          </div>
          <button
            type="button"
            className="modal-close-btn"
            onClick={onClose}
            aria-label="Close dish details"
          >
            &times;
          </button>
        </div>

        {product.image && (
          <div className="product-modal-image">
            <img src={resolveMediaUrl(product.image)} alt={product.name} />
          </div>
        )}

        <div>
          <h2 id="product-modal-title">{product.name}</h2>
          <div className="product-price-row" style={{ marginTop: '0.45rem' }}>
            <strong className="product-effective-price">
              &#8377;{Number(product.effective_price).toFixed(2)}
            </strong>
            {hasDiscount && (
              <>
                <span className="product-mrp">
                  &#8377;{Number(product.price).toFixed(2)}
                </span>
                <span className="discount-tag">
                  {product.discount_percentage}% OFF
                </span>
              </>
            )}
          </div>
        </div>

        {product.description && <p className="muted-text">{product.description}</p>}

        {product.ingredients && (
          <div className="ingredients-box">
            <strong>Ingredients</strong>
            <p>{product.ingredients}</p>
          </div>
        )}

        <dl className="summary-list">
          <div>
            <dt>Preparation Time</dt>
            <dd>{product.preparation_time_minutes} mins</dd>
          </div>
          <div>
            <dt>Availability</dt>
            <dd>{product.is_available ? 'In Stock' : 'Currently Unavailable'}</dd>
          </div>
          {product.restaurant_name && (
            <div>
              <dt>Prepared By</dt>
              <dd>
                <Link to={`/restaurants/${product.restaurant_slug}`} onClick={onClose}>
                  {product.restaurant_name}
                </Link>
              </dd>
            </div>
          )}
        </dl>

        {errMsg && (
          <div className="alert alert-error" role="alert">
            {errMsg}
          </div>
        )}

        <div className="hero-actions" style={{ justifyContent: 'space-between', alignItems: 'center' }}>
          <div className="qty-stepper">
            <button
              type="button"
              onClick={() => setQuantity((q) => Math.max(1, q - 1))}
              aria-label="Decrease quantity"
            >
              &minus;
            </button>
            <span>{quantity}</span>
            <button
              type="button"
              onClick={() => setQuantity((q) => Math.min(25, q + 1))}
              aria-label="Increase quantity"
            >
              +
            </button>
          </div>

          <button
            type="button"
            className="btn btn-primary"
            disabled={!product.is_available || isAdding}
            onClick={handleAddToCart}
          >
            {isAdding
              ? 'Adding...'
              : `Add to Cart • ₹${(Number(product.effective_price) * quantity).toFixed(2)}`}
          </button>
        </div>
      </div>
    </div>
  )
}
