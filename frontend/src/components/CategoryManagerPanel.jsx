import { useCallback, useEffect, useState } from 'react'
import { FormField } from '../components/FormField'
import { menuService } from '../services/menuService'
import { extractApiErrors } from '../utils/authStorage'

const INITIAL_CATEGORY_FORM = {
  name: '',
  description: '',
  display_order: '0',
  is_active: true,
}

export function CategoryManagerPanel() {
  const [categories, setCategories] = useState([])
  const [isLoading, setIsLoading] = useState(true)
  const [listError, setListError] = useState('')

  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(INITIAL_CATEGORY_FORM)
  const [imageFile, setImageFile] = useState(null)
  const [formErrors, setFormErrors] = useState({})
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })
  const [isSaving, setIsSaving] = useState(false)

  const loadCategories = useCallback(async () => {
    setIsLoading(true)
    setListError('')
    try {
      const data = await menuService.adminListCategories()
      setCategories(data)
    } catch (error) {
      const parsed = extractApiErrors(error, 'Failed to load categories.')
      setListError(parsed.message)
    } finally {
      setIsLoading(false)
    }
  }, [])

  useEffect(() => {
    loadCategories()
  }, [loadCategories])

  function handleChange(event) {
    const { name, value, type, checked } = event.target
    setForm((prev) => ({
      ...prev,
      [name]: type === 'checkbox' ? checked : value,
    }))
    setFormErrors((prev) => ({ ...prev, [name]: '' }))
    setStatusMsg({ type: '', text: '' })
  }

  function startEdit(cat) {
    setEditingId(cat.id)
    setForm({
      name: cat.name || '',
      description: cat.description || '',
      display_order: String(cat.display_order ?? 0),
      is_active: Boolean(cat.is_active),
    })
    setImageFile(null)
    setFormErrors({})
    setStatusMsg({ type: '', text: '' })
  }

  function resetForm() {
    setEditingId(null)
    setForm(INITIAL_CATEGORY_FORM)
    setImageFile(null)
    setFormErrors({})
  }

  async function handleSubmit(event) {
    event.preventDefault()
    setIsSaving(true)
    setFormErrors({})
    setStatusMsg({ type: '', text: '' })

    try {
      const formData = new FormData()
      formData.append('name', form.name.trim())
      formData.append('description', form.description.trim())
      formData.append('display_order', form.display_order || '0')
      formData.append('is_active', String(form.is_active))
      if (imageFile) formData.append('image', imageFile)

      if (editingId) {
        const updated = await menuService.adminUpdateCategory(editingId, formData)
        setCategories((prev) =>
          prev.map((c) => (c.id === updated.id ? updated : c)),
        )
        setStatusMsg({ type: 'success', text: `Updated category "${updated.name}".` })
      } else {
        const created = await menuService.adminCreateCategory(formData)
        setCategories((prev) => [...prev, created])
        setStatusMsg({ type: 'success', text: `Created category "${created.name}".` })
      }
      resetForm()
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not save category.')
      setStatusMsg({ type: 'error', text: parsed.message })
      setFormErrors(parsed.fieldErrors)
    } finally {
      setIsSaving(false)
    }
  }

  async function handleToggleActive(cat) {
    try {
      const updated = await menuService.adminUpdateCategory(cat.id, {
        is_active: !cat.is_active,
      })
      setCategories((prev) => prev.map((c) => (c.id === updated.id ? updated : c)))
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not update category.')
      setListError(parsed.message)
    }
  }

  return (
    <div className="admin-grid">
      <section className="panel-card">
        <div className="panel-title-row">
          <div>
            <h2>{editingId ? 'Edit Category' : 'Add Food Category'}</h2>
            <p className="panel-subtitle">
              Global categories appear in the homepage carousel and menu filters.
            </p>
          </div>
          {editingId && (
            <button type="button" className="btn btn-outline btn-sm" onClick={resetForm}>
              Cancel Edit
            </button>
          )}
        </div>

        <form className="auth-form" onSubmit={handleSubmit} noValidate>
          {statusMsg.text && (
            <div
              className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
              role="alert"
            >
              {statusMsg.text}
            </div>
          )}

          <FormField
            id="cat-name"
            name="name"
            label="Category Name"
            value={form.name}
            onChange={handleChange}
            placeholder="e.g. Biryani"
            required
            error={formErrors.name}
          />

          <div className="form-field">
            <label htmlFor="cat-desc">Description</label>
            <textarea
              id="cat-desc"
              name="description"
              rows="2"
              value={form.description}
              onChange={handleChange}
              placeholder="Short description..."
            />
          </div>

          <div className="form-row-2">
            <FormField
              id="cat-order"
              name="display_order"
              label="Display Order"
              type="number"
              value={form.display_order}
              onChange={handleChange}
              error={formErrors.display_order}
            />

            <div className="form-field">
              <label htmlFor="cat-image">Category Image</label>
              <input
                id="cat-image"
                type="file"
                accept="image/png,image/jpeg,image/webp"
                onChange={(e) => setImageFile(e.target.files?.[0] || null)}
              />
              {formErrors.image && <p className="field-error">{formErrors.image}</p>}
            </div>
          </div>

          <label className="checkbox-row">
            <input
              type="checkbox"
              name="is_active"
              checked={form.is_active}
              onChange={handleChange}
            />
            <span>Active on Platform</span>
          </label>

          <button type="submit" className="btn btn-primary" disabled={isSaving}>
            {isSaving ? 'Saving...' : editingId ? 'Update Category' : 'Create Category'}
          </button>
        </form>
      </section>

      <section className="panel-card">
        <div className="panel-title-row">
          <div>
            <h2>Food Categories ({categories.length})</h2>
            <p className="panel-subtitle">Ordered by display order and name.</p>
          </div>
          <button
            type="button"
            className="btn btn-outline btn-sm"
            onClick={loadCategories}
            disabled={isLoading}
          >
            Refresh
          </button>
        </div>

        {listError && (
          <div className="alert alert-error" role="alert">
            {listError}
          </div>
        )}

        {isLoading ? (
          <p className="muted-text">Loading categories...</p>
        ) : (
          <div className="table-scroll">
            <table className="users-table">
              <thead>
                <tr>
                  <th>Category</th>
                  <th>Order</th>
                  <th>Status</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {categories.map((cat) => (
                  <tr key={cat.id}>
                    <td>
                      <strong>{cat.name}</strong>
                      <div className="table-subtext">{cat.description || '—'}</div>
                    </td>
                    <td>{cat.display_order}</td>
                    <td>
                      <span
                        className={`status-pill ${cat.is_active ? 'active' : 'inactive'}`}
                      >
                        {cat.is_active ? 'Active' : 'Hidden'}
                      </span>
                    </td>
                    <td>
                      <div className="table-actions">
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          onClick={() => handleToggleActive(cat)}
                        >
                          {cat.is_active ? 'Hide' : 'Show'}
                        </button>
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          onClick={() => startEdit(cat)}
                        >
                          Edit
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
  )
}
