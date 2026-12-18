import { useState } from 'react'
import { menuService } from '../services/menuService'
import { extractApiErrors } from '../utils/authStorage'

const PROMPT_EXAMPLES = [
  'Add 5 Hyderabadi biryani and dessert dishes for my restaurant',
  'Chicken Dum Biryani 320 offer 279, Paneer 65 veg 220, Mutton Kebab 360, Double Ka Meetha 140, Irani Chai 45',
  'Create a vegetarian South Indian breakfast menu with 5 items',
  'Add 4 wood-fired pizzas and 2 desserts',
]

export function AiMenuAgentPanel({ assignedRestaurant, categories = [], onMenuAdded }) {
  const [prompt, setPrompt] = useState('')
  const [generateImages, setGenerateImages] = useState(true)
  const [draftDishes, setDraftDishes] = useState([])
  const [agentSummary, setAgentSummary] = useState('')
  const [agentEngine, setAgentEngine] = useState('')
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })
  const [isGenerating, setIsGenerating] = useState(false)
  const [isCommitting, setIsCommitting] = useState(false)

  if (!assignedRestaurant) return null

  async function handleGenerate(autoSave = false) {
    if (!prompt.trim() || prompt.trim().length < 4) {
      setStatusMsg({
        type: 'error',
        text: 'Please describe the dishes or menu you want the AI agent to create.',
      })
      return
    }

    setIsGenerating(true)
    setStatusMsg({ type: '', text: '' })

    try {
      const data = await menuService.partnerGenerateAIMenu({
        prompt: prompt.trim(),
        auto_save: autoSave,
        generate_images: generateImages,
      })

      if (autoSave) {
        setDraftDishes([])
        setAgentSummary('')
        setStatusMsg({
          type: 'success',
          text: `AI Agent added ${data.saved_count} dishes directly to ${assignedRestaurant.name}!`,
        })
        setPrompt('')
        onMenuAdded?.(data.created_products || [])
      } else {
        setDraftDishes(data.dishes || [])
        setAgentSummary(data.summary || '')
        setAgentEngine(data.engine || '')
        if (!data.dishes || data.dishes.length === 0) {
          setStatusMsg({
            type: 'error',
            text: 'No dishes could be parsed from that prompt. Try naming dishes with prices or choosing a cuisine style.',
          })
        }
      }
    } catch (error) {
      const parsed = extractApiErrors(error, 'AI Menu Agent could not process your prompt.')
      setStatusMsg({ type: 'error', text: parsed.message })
    } finally {
      setIsGenerating(false)
    }
  }

  function updateDraftField(index, field, value) {
    setDraftDishes((prev) =>
      prev.map((item, idx) => (idx === index ? { ...item, [field]: value } : item)),
    )
  }

  function removeDraftRow(index) {
    setDraftDishes((prev) => prev.filter((_, idx) => idx !== index))
  }

  async function handleCommitDrafts() {
    if (draftDishes.length === 0) return

    setIsCommitting(true)
    setStatusMsg({ type: '', text: '' })

    try {
      const payloadDishes = draftDishes.map((d) => ({
        name: String(d.name || '').trim(),
        category: d.category ? Number(d.category) : null,
        description: d.description || '',
        ingredients: d.ingredients || '',
        price: d.price,
        discounted_price:
          d.discounted_price !== '' && d.discounted_price !== null
            ? d.discounted_price
            : null,
        dietary_type: d.dietary_type || 'VEG',
        preparation_time_minutes: Number(d.preparation_time_minutes || 20),
        is_bestseller: Boolean(d.is_bestseller),
        is_available: Boolean(d.is_available ?? true),
      }))

      const data = await menuService.partnerCommitAIMenu({
        dishes: payloadDishes,
        generate_images: generateImages,
      })

      setDraftDishes([])
      setAgentSummary('')
      setPrompt('')
      setStatusMsg({
        type: 'success',
        text: `Added ${data.saved_count} AI-generated dishes to ${assignedRestaurant.name}!`,
      })
      onMenuAdded?.(data.created_products || [])
    } catch (error) {
      const parsed = extractApiErrors(error, 'Could not save generated dishes.')
      setStatusMsg({ type: 'error', text: parsed.message })
    } finally {
      setIsCommitting(false)
    }
  }

  return (
    <section className="panel-card ai-agent-card">
      <div className="panel-title-row">
        <div>
          <span className="eyebrow">AI Menu Assistant</span>
          <h2>Build {assignedRestaurant.name}&apos;s Menu with AI</h2>
          <p className="panel-subtitle">
            Describe your dishes, prices, or cuisine style in plain English. The AI
            agent structures categories, veg/non-veg tags, descriptions, and dish images
            for your restaurant.
          </p>
        </div>
        {agentEngine && (
          <span className="role-badge" data-role="RESTAURANT">
            {agentEngine}
          </span>
        )}
      </div>

      {statusMsg.text && (
        <div
          className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
          role="alert"
        >
          {statusMsg.text}
        </div>
      )}

      <div className="ai-prompt-examples">
        {PROMPT_EXAMPLES.map((example) => (
          <button
            key={example}
            type="button"
            className="ai-example-chip"
            onClick={() => {
              setPrompt(example)
              setStatusMsg({ type: '', text: '' })
            }}
          >
            {example}
          </button>
        ))}
      </div>

      <div className="form-field">
        <label htmlFor="ai-menu-prompt">Your Menu Prompt</label>
        <textarea
          id="ai-menu-prompt"
          rows="3"
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          placeholder="e.g. Add Chicken Dum Biryani 320 offer 279, Paneer Tikka veg 250, Garlic Naan 60, Gulab Jamun 99"
        />
      </div>

      <div className="ai-controls-row">
        <label className="checkbox-row">
          <input
            type="checkbox"
            checked={generateImages}
            onChange={(e) => setGenerateImages(e.target.checked)}
          />
          <span>Auto-generate dish thumbnails</span>
        </label>

        <div className="hero-actions">
          <button
            type="button"
            className="btn btn-outline"
            disabled={isGenerating || isCommitting}
            onClick={() => handleGenerate(false)}
          >
            {isGenerating ? 'Thinking...' : 'Generate Preview'}
          </button>
          <button
            type="button"
            className="btn btn-primary"
            disabled={isGenerating || isCommitting}
            onClick={() => handleGenerate(true)}
          >
            {isGenerating ? 'Adding Menu...' : 'Generate & Add to Menu'}
          </button>
        </div>
      </div>

      {draftDishes.length > 0 && (
        <div className="ai-preview-section">
          <div className="panel-title-row">
            <div>
              <h3>Preview &amp; Edit ({draftDishes.length} dishes)</h3>
              {agentSummary && <p className="table-subtext">{agentSummary}</p>}
            </div>
            <div className="hero-actions">
              <button
                type="button"
                className="btn btn-outline btn-sm"
                onClick={() => setDraftDishes([])}
                disabled={isCommitting}
              >
                Discard
              </button>
              <button
                type="button"
                className="btn btn-primary btn-sm"
                onClick={handleCommitDrafts}
                disabled={isCommitting}
              >
                {isCommitting
                  ? 'Saving...'
                  : `Add ${draftDishes.length} Dishes to ${assignedRestaurant.name}`}
              </button>
            </div>
          </div>

          <div className="table-scroll">
            <table className="users-table">
              <thead>
                <tr>
                  <th>Dish Name</th>
                  <th>Category</th>
                  <th>Diet</th>
                  <th>Price (₹)</th>
                  <th>Offer (₹)</th>
                  <th>Bestseller</th>
                  <th>Remove</th>
                </tr>
              </thead>
              <tbody>
                {draftDishes.map((dish, idx) => (
                  <tr key={`${dish.name}-${idx}`}>
                    <td>
                      <input
                        type="text"
                        className="inline-table-input"
                        value={dish.name}
                        onChange={(e) => updateDraftField(idx, 'name', e.target.value)}
                      />
                    </td>
                    <td>
                      <select
                        className="inline-table-input"
                        value={dish.category || ''}
                        onChange={(e) =>
                          updateDraftField(
                            idx,
                            'category',
                            e.target.value ? Number(e.target.value) : null,
                          )
                        }
                      >
                        <option value="">Uncategorized</option>
                        {categories.map((c) => (
                          <option key={c.id} value={c.id}>
                            {c.name}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>
                      <select
                        className="inline-table-input"
                        value={dish.dietary_type}
                        onChange={(e) =>
                          updateDraftField(idx, 'dietary_type', e.target.value)
                        }
                      >
                        <option value="VEG">Veg</option>
                        <option value="NON_VEG">Non-Veg</option>
                        <option value="EGGETARIAN">Egg</option>
                        <option value="VEGAN">Vegan</option>
                      </select>
                    </td>
                    <td>
                      <input
                        type="number"
                        className="inline-table-input inline-num"
                        value={dish.price}
                        onChange={(e) => updateDraftField(idx, 'price', e.target.value)}
                      />
                    </td>
                    <td>
                      <input
                        type="number"
                        className="inline-table-input inline-num"
                        value={dish.discounted_price ?? ''}
                        placeholder="—"
                        onChange={(e) =>
                          updateDraftField(idx, 'discounted_price', e.target.value || null)
                        }
                      />
                    </td>
                    <td>
                      <input
                        type="checkbox"
                        checked={Boolean(dish.is_bestseller)}
                        onChange={(e) =>
                          updateDraftField(idx, 'is_bestseller', e.target.checked)
                        }
                      />
                    </td>
                    <td>
                      <button
                        type="button"
                        className="btn btn-outline btn-sm"
                        onClick={() => removeDraftRow(idx)}
                      >
                        &times;
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  )
}
