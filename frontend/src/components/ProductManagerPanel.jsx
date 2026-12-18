import { useCallback, useEffect, useRef, useState } from 'react'
import { resolveMediaUrl } from '../services/api'
import { menuService } from '../services/menuService'
import { extractApiErrors } from '../utils/authStorage'
import { AiMenuAgentPanel } from './AiMenuAgentPanel'
import { FormField } from './FormField'
import { DietaryDot } from './ProductCard'

const INITIAL_PRODUCT_FORM = {
  restaurant: '',
  category: '',
  name: '',
  description: '',
  ingredients: '',
  price: '',
  discounted_price: '',
  dietary_type: 'VEG',
  preparation_time_minutes: '20',
  is_available: true,
  is_bestseller: false,
  is_featured: false,
}

export function ProductManagerPanel({
  mode = 'partner',
  restaurants = [],
  assignedRestaurant = null,
}) {
  const isAdmin = mode === 'admin'

  const [categories, setCategories] = useState([])
  const [products, setProducts] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [listError, setListError] = useState('')

  const [filterRestaurant, setFilterRestaurant] = useState('')
  const [editingId, setEditingId] = useState(null)
  const [editingImageUrl, setEditingImageUrl] = useState('')
  const [form, setForm] = useState(INITIAL_PRODUCT_FORM)
  const [imageFile, setImageFile] = useState(null)
  const [localPreviewUrl, setLocalPreviewUrl] = useState('')
  const fileInputRef = useRef(null)
  const [formErrors, setFormErrors] = useState({})
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })
  const [isSaving, setIsSaving] = useState(false)

  useEffect(() => {
    if (!imageFile) {
      setLocalPreviewUrl('')
      return undefined
    }
    const objectUrl = URL.createObjectURL(imageFile)
    setLocalPreviewUrl(objectUrl)
    return () => URL.revokeObjectURL(objectUrl)
  }, [imageFile])

  const loadData = useCallback(async () => {
    if (!isAdmin && !assignedRestaurant) {
      setProducts([])
      setIsLoading(false)
      return
    }
    setIsLoading(true)
    setListError('')
    try {
      const [catsData, prodsData] = await Promise.all([
        menuService.listCategories(),
        isAdmin
          ? menuService.adminListProducts(
              filterRestaurant ? { restaurant: filterRestaurant } : {},
            )
          : menuService.partnerListProducts(),
      ])
      setCategories(catsData)
      setProducts(prodsData)
    } catch (error) {
      const parsed = extractApiErrors(error, 'Failed to load menu products.')
      setListError(parsed.message)
    } finally {
      setIsLoading(false)
    }
  }, [isAdmin, assignedRestaurant, filterRestaurant])

  useEffect(() => {
    loadData()
  }, [loadData])

  useEffect(() => {
    if (isAdmin && !editingId && !form.restaurant && restaurants.length > 0) {
      setForm((prev) => ({ ...prev, restaurant: String(restaurants[0].id) }))
    }
  }, [isAdmin, restaurants, editingId, form.restaurant])

  function handleChange(event) {
    const { name, value, type, checked } = event.target
    setForm((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
    }))
    setFormErrors((prev) => ({ ...prev, [name]: '' }))
    setStatusMsg({ type: '', text: '' })
  }

  function startEdit(item) {
    setEditingId(item.id)
    setEditingImageUrl(item.image || '')
    setForm({
      restaurant: String(item.restaurant || assignedRestaurant?.id || ''),
      category: item.category ? String(item.category) : '',
      name: item.name || '',
      description: item.description || '',
      ingredients: item.ingredients || '',
      price: String(item.price ?? ''),
      discounted_price: item.discounted_price ? String(item.discounted_price) : '',
      dietary_type: item.dietary_type || 'VEG',
      preparation_time_minutes: String(item.preparation_time_minutes ?? 20),
      is_available: Boolean(item.is_available),
      is_bestseller: Boolean(item.is_bestseller),
      is_featured: Boolean(item.is_featured),
    })
    setImageFile(null)
    if (fileInputRef.current) fileInputRef.current.value = ''
    setFormErrors({})
    setStatusMsg({ type: '', text: '' })
  }

  function resetForm() {
    setEditingId(null)
    setEditingImageUrl('')
    setForm({
      ...INITIAL_PRODUCT_FORM,
      restaurant: isAdmin && restaurants[0] ? String(restaurants[0].id) : '',
    })
    setImageFile(null)
    if (fileInputRef.current) fileInputRef.current.value = ''
    setFormErrors({})
  }

  async function handleSubmit(event) {
    event.preventDefault()
    if (isAdmin && !form.restaurant) {
      setFormErrors({ restaurant: 'Please select a restaurant first.' })
      return
    }
    if (!isAdmin && !assignedRestaurant) {
      setStatusMsg({
        type: 'error',
        text: 'No restaurant is assigned to your account.',
      })
      return
    }

    setIsSaving(true)
    setFormErrors({})
    setStatusMsg({ type: '', text: '' })

    try {
      const formData = new FormData()
      if (isAdmin) {
        formData.append('restaurant', form.restaurant)
      }
      if (form.category) formData.append('category', form.category)
      formData.append('name', form.name.trim())
      formData.append('description', form.description.trim())
      formData.append('ingredients', form.ingredients.trim())
      formData.append('price', form.price)
      formData.append('discounted_price', form.discounted_price.trim())
      formData.append('dietary_type', form.dietary_type)
      formData.append('preparation_time_minutes', form.preparation_time_minutes || '20')
      formData.append('is_available', String(form.is_available))
      formData.append('is_bestseller', String(form.is_bestseller))
      formData.append('is_featured', String(form.is_featured))
      if (imageFile) formData.append('image', imageFile)

      if (editingId) {
        const updated = isAdmin
          ? await menuService.adminUpdateProduct(editingId, formData)
          : await menuService.partnerUpdateProduct(editingId, formData)
        setProducts((prev) =>
          prev.map((item) => (item.id === updated.id ? updated : item)),
        )
        setStatusMsg({ type: 'success', text: `Updated dish "${updated.name}".` })
      } else {
        const created = isAdmin
          ? await menuService.adminCreateProduct(formData)
          : await menuService.partnerCreateProduct(formData)
        setProducts((prev) => [created, ...prev])
        setStatusMsg({ type: 'success', text: `Added dish "${created.name}".` })
      }

      resetForm()
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not save dish.')
      setStatusMsg({ type: 'error', text: parsed.message })
      setFormErrors(parsed.fieldErrors)
    } finally {
      setIsSaving(false)
    }
  }

  async function handleToggleAvailability(item) {
    try {
      const updated = isAdmin
        ? await menuService.adminUpdateProduct(item.id, {
            is_available: !item.is_available,
          })
        : await menuService.partnerUpdateProduct(item.id, {
            is_available: !item.is_available,
          })
      setProducts((prev) => prev.map((p) => (p.id === updated.id ? updated : p)))
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not update availability.')
      setListError(parsed.message)
    }
  }

  async function handleDelete(item) {
    try {
      if (isAdmin) {
        await menuService.adminDeleteProduct(item.id)
      } else {
        await menuService.partnerDeleteProduct(item.id)
      }
      setProducts((prev) => prev.filter((p) => p.id !== item.id))
      if (editingId === item.id) resetForm()
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not delete dish.')
      setListError(parsed.message)
    }
  }

  const canRenderForm = isAdmin ? restaurants.length > 0 : Boolean(assignedRestaurant)

  return (
    <div className="menu-workspace-stack">
      {!isAdmin && assignedRestaurant && (
        <AiMenuAgentPanel
          assignedRestaurant={assignedRestaurant}
          categories={categories}
          onMenuAdded={loadData}
        />
      )}

      <div className="admin-grid">
      <section className="panel-card">
        <div className="panel-title-row">
          <div>
            <h2>{editingId ? 'Edit Dish' : 'Add Food Item'}</h2>
            <p className="panel-subtitle">
              {isAdmin
                ? 'Manage menu items across all platform restaurants.'
                : assignedRestaurant
                  ? `Automatically added to ${assignedRestaurant.name}.`
                  : 'Register or get assigned a restaurant first.'}
            </p>
          </div>
          {editingId && (
            <button type="button" className="btn btn-outline btn-sm" onClick={resetForm}>
              Cancel Edit
            </button>
          )}
        </div>

        {!canRenderForm ? (
          <p className="muted-text">
            {isAdmin
              ? 'Create a restaurant first before adding menu dishes.'
              : 'Complete your restaurant registration before adding food items.'}
          </p>
        ) : (
          <form className="auth-form" onSubmit={handleSubmit} noValidate>
            {statusMsg.text && (
              <div
                className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
                role="alert"
              >
                {statusMsg.text}
              </div>
            )}

            {isAdmin ? (
              <div className="form-row-2">
                <div className="form-field">
                  <label htmlFor="prod-restaurant">
                    Restaurant <span className="required-mark">*</span>
                  </label>
                  <select
                    id="prod-restaurant"
                    name="restaurant"
                    value={form.restaurant}
                    onChange={handleChange}
                    required
                  >
                    <option value="">Select restaurant...</option>
                    {restaurants.map((rest) => (
                      <option key={rest.id} value={rest.id}>
                        {rest.name} ({rest.area})
                      </option>
                    ))}
                  </select>
                  {formErrors.restaurant && (
                    <p className="field-error">{formErrors.restaurant}</p>
                  )}
                </div>

                <div className="form-field">
                  <label htmlFor="prod-category">Food Category</label>
                  <select
                    id="prod-category"
                    name="category"
                    value={form.category}
                    onChange={handleChange}
                  >
                    <option value="">Uncategorized</option>
                    {categories.map((cat) => (
                      <option key={cat.id} value={cat.id}>
                        {cat.name}
                      </option>
                    ))}
                  </select>
                  {formErrors.category && (
                    <p className="field-error">{formErrors.category}</p>
                  )}
                </div>
              </div>
            ) : (
              <div className="form-field">
                <label htmlFor="prod-category">Food Category</label>
                <select
                  id="prod-category"
                  name="category"
                  value={form.category}
                  onChange={handleChange}
                >
                  <option value="">Uncategorized</option>
                  {categories.map((cat) => (
                    <option key={cat.id} value={cat.id}>
                      {cat.name}
                    </option>
                  ))}
                </select>
                {formErrors.category && (
                  <p className="field-error">{formErrors.category}</p>
                )}
              </div>
            )}

            <FormField
              id="prod-name"
              name="name"
              label="Dish Name"
              value={form.name}
              onChange={handleChange}
              placeholder="e.g. Hyderabadi Chicken Dum Biryani"
              required
              error={formErrors.name}
            />

            <div className="form-field">
              <label htmlFor="prod-description">Description</label>
              <textarea
                id="prod-description"
                name="description"
                rows="2"
                value={form.description}
                onChange={handleChange}
                placeholder="Describe flavor, portion size, and accompaniments..."
              />
            </div>

            <FormField
              id="prod-ingredients"
              name="ingredients"
              label="Ingredients (Optional)"
              value={form.ingredients}
              onChange={handleChange}
              placeholder="e.g. Aged basmati rice, saffron, mint, ghee"
              error={formErrors.ingredients}
            />

            <div className="form-row-2">
              <FormField
                id="prod-price"
                name="price"
                label="Regular Price (₹)"
                type="number"
                value={form.price}
                onChange={handleChange}
                required
                error={formErrors.price}
              />
              <FormField
                id="prod-discount"
                name="discounted_price"
                label="Offer Price (₹, Optional)"
                type="number"
                value={form.discounted_price}
                onChange={handleChange}
                placeholder="Must be < regular price"
                error={formErrors.discounted_price}
              />
            </div>

            <div className="form-row-2">
              <div className="form-field">
                <label htmlFor="prod-diet">Dietary Type</label>
                <select
                  id="prod-diet"
                  name="dietary_type"
                  value={form.dietary_type}
                  onChange={handleChange}
                >
                  <option value="VEG">Vegetarian</option>
                  <option value="NON_VEG">Non-Vegetarian</option>
                  <option value="EGGETARIAN">Eggetarian</option>
                  <option value="VEGAN">Vegan</option>
                </select>
              </div>
              <FormField
                id="prod-prep"
                name="preparation_time_minutes"
                label="Prep Time (mins)"
                type="number"
                value={form.preparation_time_minutes}
                onChange={handleChange}
                error={formErrors.preparation_time_minutes}
              />
            </div>

            <div className="form-field">
              <label htmlFor="prod-image">Dish Photo (JPG/PNG/WEBP)</label>
              <input
                ref={fileInputRef}
                id="prod-image"
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={(e) => setImageFile(e.target.files?.[0] || null)}
              />
              {(localPreviewUrl || editingImageUrl) && (
                <div className="upload-preview-row">
                  <img
                    src={localPreviewUrl || resolveMediaUrl(editingImageUrl)}
                    alt="Dish preview"
                    className="upload-preview-thumb"
                  />
                  <span className="table-subtext">
                    {localPreviewUrl ? 'Selected photo preview' : 'Current saved dish photo'}
                  </span>
                </div>
              )}
              {formErrors.image && <p className="field-error">{formErrors.image}</p>}
            </div>

            <div className="checkbox-grid">
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  name="is_available"
                  checked={form.is_available}
                  onChange={handleChange}
                />
                <span>Available</span>
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  name="is_bestseller"
                  checked={form.is_bestseller}
                  onChange={handleChange}
                />
                <span>Bestseller</span>
              </label>
              <label className="checkbox-row">
                <input
                  type="checkbox"
                  name="is_featured"
                  checked={form.is_featured}
                  onChange={handleChange}
                />
                <span>Featured</span>
              </label>
            </div>

            <button type="submit" className="btn btn-primary" disabled={isSaving}>
              {isSaving ? 'Saving Dish...' : editingId ? 'Update Dish' : 'Add Food Item'}
            </button>
          </form>
        )}
      </section>

      <section className="panel-card">
        <div className="panel-title-row">
          <div>
            <h2>
              {isAdmin
                ? `All Platform Menu Items (${products.length})`
                : `${assignedRestaurant?.name || 'Restaurant'} Menu (${products.length})`}
            </h2>
            <p className="panel-subtitle">
              {isAdmin
                ? 'Live dishes across all restaurants.'
                : 'Only food items belonging to your assigned restaurant.'}
            </p>
          </div>
          <div className="hero-actions">
            {isAdmin && (
              <select
                value={filterRestaurant}
                onChange={(e) => setFilterRestaurant(e.target.value)}
                aria-label="Filter menu by restaurant"
                style={{
                  padding: '0.42rem 0.7rem',
                  borderRadius: '8px',
                  border: '1px solid var(--border)',
                }}
              >
                <option value="">All Restaurants</option>
                {restaurants.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name}
                  </option>
                ))}
              </select>
            )}
            <button
              type="button"
              className="btn btn-outline btn-sm"
              onClick={loadData}
              disabled={isLoading}
            >
              Refresh
            </button>
          </div>
        </div>

        {listError && (
          <div className="alert alert-error" role="alert">
            {listError}
          </div>
        )}

        {isLoading ? (
          <p className="muted-text">Loading menu items...</p>
        ) : products.length === 0 ? (
          <p className="muted-text">
            {isAdmin
              ? 'No dishes found across platform restaurants.'
              : 'Your restaurant has no dishes yet. Add your first food item on the left.'}
          </p>
        ) : (
          <div className="table-scroll">
            <table className="users-table">
              <thead>
                <tr>
                  <th>Dish</th>
                  <th>Price</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {products.map((item) => (
                  <tr key={item.id}>
                    <td>
                      <div className="menu-item-cell">
                        {item.image ? (
                          <img
                            src={resolveMediaUrl(item.image)}
                            alt={item.name}
                            className="menu-thumb-img"
                            loading="lazy"
                          />
                        ) : (
                          <div className="menu-thumb-fallback" aria-hidden="true">
                            {item.name.slice(0, 2).toUpperCase()}
                          </div>
                        )}
                        <div>
                          <div style={{ display: 'flex', alignItems: 'center', gap: '0.45rem' }}>
                            <DietaryDot type={item.dietary_type} />
                            <strong>{item.name}</strong>
                          </div>
                          <div className="table-subtext">
                            {isAdmin ? `${item.restaurant_name} • ` : ''}
                            {item.category_name || 'Uncategorized'}
                            {item.is_bestseller ? ' • Bestseller' : ''}
                          </div>
                        </div>
                      </div>
                    </td>
                    <td>
                      <strong>&#8377;{item.effective_price}</strong>
                      {item.discounted_price && (
                        <div className="table-subtext">MRP &#8377;{item.price}</div>
                      )}
                    </td>
                    <td>
                      <span
                        className={`status-pill ${item.is_available ? 'active' : 'inactive'}`}
                      >
                        {item.is_available ? 'Available' : 'Out of Stock'}
                      </span>
                    </td>
                    <td>
                      <div className="table-actions">
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          onClick={() => handleToggleAvailability(item)}
                        >
                          {item.is_available ? 'Pause' : 'Enable'}
                        </button>
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          onClick={() => startEdit(item)}
                        >
                          Edit
                        </button>
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          onClick={() => handleDelete(item)}
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
      </div>
    </div>
  )
}
