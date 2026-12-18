import { useCart } from '../hooks/useCart'

export function CartConflictModal() {
  const { conflictPrompt, confirmReplaceCart, dismissConflict } = useCart()

  if (!conflictPrompt) return null

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="cart-conflict-title"
      onClick={dismissConflict}
    >
      <div className="modal-panel" style={{ maxWidth: '460px' }} onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <span className="eyebrow">Single-Restaurant Cart</span>
            <h2 id="cart-conflict-title">Replace items in cart?</h2>
          </div>
          <button
            type="button"
            className="modal-close-btn"
            onClick={dismissConflict}
            aria-label="Cancel"
          >
            &times;
          </button>
        </div>

        <p className="muted-text">
          Your cart currently contains dishes from{' '}
          <strong>{conflictPrompt.currentRestaurant}</strong>. Do you want to clear
          your existing cart and add items from{' '}
          <strong>{conflictPrompt.newRestaurant}</strong> instead?
        </p>

        <div className="hero-actions" style={{ justifyContent: 'flex-end' }}>
          <button type="button" className="btn btn-outline" onClick={dismissConflict}>
            Keep Existing Cart
          </button>
          <button type="button" className="btn btn-primary" onClick={confirmReplaceCart}>
            Clear Cart &amp; Add
          </button>
        </div>
      </div>
    </div>
  )
}
