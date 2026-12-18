import { useState } from 'react'
import { platformService } from '../../services/platformService'
import { orderService } from '../../services/orderService'
import { deliveryService } from '../../services/deliveryService'
import { extractApiErrors } from '../../utils/authStorage'

export function AdminCommissionsPanel({
  commissionsData,
  deliveryAssignments,
  onReload,
}) {
  const [rateInputs, setRateInputs] = useState({})
  const [reasonInputs, setReasonInputs] = useState({})
  const [payoutNotes, setPayoutNotes] = useState('')
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })
  const [busyId, setBusyId] = useState(null)

  async function handleUpdateRate(rest) {
    const newRate = rateInputs[rest.id] ?? rest.commission_percentage
    setBusyId(`rate-${rest.id}`)
    setStatusMsg({ type: '', text: '' })
    try {
      await platformService.adminUpdateRestaurantCommission(
        rest.id,
        newRate,
        reasonInputs[rest.id] || '',
      )
      setStatusMsg({
        type: 'success',
        text: `Updated commission for ${rest.name} to ${newRate}%. Historical orders preserve their original snapshots.`,
      })
      await onReload()
    } catch (error) {
      setStatusMsg({
        type: 'error',
        text: extractApiErrors(error, 'Failed to update commission rate.').message,
      })
    } finally {
      setBusyId(null)
    }
  }

  async function handleSettleRestaurant(rest) {
    setBusyId(`settle-${rest.id}`)
    setStatusMsg({ type: '', text: '' })
    try {
      const res = await platformService.adminCreateRestaurantSettlement(
        rest.id,
        payoutNotes || 'Batch settlement processed by Platform Admin',
        true,
      )
      setStatusMsg({
        type: 'success',
        text: `Settled ${res.settlement_reference} for ${rest.name}: ₹${res.net_payable} (${res.orders_count} order(s)).`,
      })
      await onReload()
    } catch (error) {
      setStatusMsg({
        type: 'error',
        text: extractApiErrors(error, 'Could not settle balance.').message,
      })
    } finally {
      setBusyId(null)
    }
  }

  async function handleSettleDelivery(assignmentId) {
    setBusyId(`dp-${assignmentId}`)
    setStatusMsg({ type: '', text: '' })
    try {
      await deliveryService.adminSettleEarning(assignmentId)
      setStatusMsg({ type: 'success', text: `Settled delivery assignment #${assignmentId}.` })
      await onReload()
    } catch (error) {
      setStatusMsg({
        type: 'error',
        text: extractApiErrors(error, 'Failed to settle rider earning.').message,
      })
    } finally {
      setBusyId(null)
    }
  }

  const restaurants = commissionsData?.restaurants || []
  const history = commissionsData?.commission_history || []
  const settlements = commissionsData?.settlements || []
  const unsettledDeliveries = (deliveryAssignments || []).filter(
    (a) => a.status === 'DELIVERED' && a.settlement_status === 'PENDING',
  )

  return (
    <div className="menu-workspace-stack">
      {statusMsg.text && (
        <div
          className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
          role="alert"
        >
          {statusMsg.text}
        </div>
      )}

      <section className="panel-card">
        <div className="panel-title-row">
          <div>
            <h2>Restaurant Commissions &amp; Payable Balances</h2>
            <p className="panel-subtitle">
              Default rate: <strong>{commissionsData?.default_commission_percentage ?? '15.00'}%</strong>.
              Changing a restaurant rate never alters historical order snapshots.
            </p>
          </div>
          <input
            type="text"
            className="inline-table-input"
            style={{ maxWidth: '240px' }}
            placeholder="Settlement payout ref / note..."
            value={payoutNotes}
            onChange={(e) => setPayoutNotes(e.target.value)}
          />
        </div>

        <div className="table-scroll" style={{ marginTop: '0.75rem' }}>
          <table className="users-table">
            <thead>
              <tr>
                <th>Restaurant</th>
                <th>Commission Rate (%)</th>
                <th>Unsettled Delivered</th>
                <th>Payable Breakdown</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {restaurants.map((r) => (
                <tr key={r.id}>
                  <td>
                    <strong>{r.name}</strong>
                    <div className="table-subtext">
                      {r.city} &bull; {r.approval_status}
                    </div>
                  </td>
                  <td>
                    <div className="table-actions">
                      <input
                        type="number"
                        step="0.5"
                        min="0"
                        max="50"
                        className="inline-table-input"
                        style={{ width: '80px' }}
                        value={rateInputs[r.id] ?? r.commission_percentage}
                        onChange={(e) =>
                          setRateInputs((prev) => ({ ...prev, [r.id]: e.target.value }))
                        }
                      />
                      <input
                        type="text"
                        className="inline-table-input"
                        style={{ width: '130px' }}
                        placeholder="Reason"
                        value={reasonInputs[r.id] ?? ''}
                        onChange={(e) =>
                          setReasonInputs((prev) => ({ ...prev, [r.id]: e.target.value }))
                        }
                      />
                    </div>
                  </td>
                  <td>{r.unsettled_orders_count} orders</td>
                  <td>
                    <strong>&#8377;{r.unsettled_net_payable}</strong>
                    <div className="table-subtext">
                      Gross &#8377;{r.unsettled_gross_sales} &minus; Comm &#8377;{r.unsettled_commission}
                    </div>
                  </td>
                  <td>
                    <div className="table-actions">
                      <button
                        type="button"
                        className="btn btn-outline btn-sm"
                        disabled={busyId === `rate-${r.id}`}
                        onClick={() => handleUpdateRate(r)}
                      >
                        Save Rate
                      </button>
                      <button
                        type="button"
                        className="btn btn-primary btn-sm"
                        disabled={
                          busyId === `settle-${r.id}` || r.unsettled_orders_count === 0
                        }
                        onClick={() => handleSettleRestaurant(r)}
                      >
                        Settle Payout
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <div className="two-column-grid">
        <section className="panel-card">
          <h2>Restaurant Settlement History ({settlements.length})</h2>
          {settlements.length === 0 ? (
            <p className="muted-text">No restaurant settlements recorded yet.</p>
          ) : (
            <div className="table-scroll">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>Reference</th>
                    <th>Restaurant</th>
                    <th>Net Payout</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {settlements.map((s) => (
                    <tr key={s.id}>
                      <td>
                        <strong>{s.settlement_reference}</strong>
                        <div className="table-subtext">{s.orders_count} orders</div>
                      </td>
                      <td>{s.restaurant_name}</td>
                      <td>
                        <strong>&#8377;{s.net_payable}</strong>
                        <div className="table-subtext">Comm: &#8377;{s.commission_deducted}</div>
                      </td>
                      <td>
                        <span className={`status-pill ${s.status === 'SETTLED' ? 'active' : 'inactive'}`}>
                          {s.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="panel-card">
          <h2>Pending Rider Payouts ({unsettledDeliveries.length})</h2>
          {unsettledDeliveries.length === 0 ? (
            <p className="muted-text">All delivered rider payouts are settled.</p>
          ) : (
            <div className="table-scroll">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>Order</th>
                    <th>Rider</th>
                    <th>Earning</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {unsettledDeliveries.map((a) => (
                    <tr key={a.id}>
                      <td><strong>{a.order_number}</strong></td>
                      <td>@{a.delivery_partner_username}</td>
                      <td>&#8377;{a.total_earning}</td>
                      <td>
                        <button
                          type="button"
                          className="btn btn-primary btn-sm"
                          disabled={busyId === `dp-${a.id}`}
                          onClick={() => handleSettleDelivery(a.id)}
                        >
                          Settle
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      <section className="panel-card">
        <h2>Commission Rate Change Audit Trail</h2>
        {history.length === 0 ? (
          <p className="muted-text">No commission rate modifications logged yet.</p>
        ) : (
          <div className="table-scroll">
            <table className="users-table">
              <thead>
                <tr>
                  <th>Restaurant</th>
                  <th>Rate Change</th>
                  <th>Reason</th>
                  <th>Changed By</th>
                </tr>
              </thead>
              <tbody>
                {history.map((h) => (
                  <tr key={h.id}>
                    <td><strong>{h.restaurant_name}</strong></td>
                    <td>{h.previous_rate}% &rarr; {h.new_rate}%</td>
                    <td>{h.reason || '—'}</td>
                    <td>@{h.changed_by_username}</td>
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

export function AdminPaymentsPanel({ payments, onReload }) {
  const [filters, setFilters] = useState({ status: '', payment_method: '', search: '' })
  const [filteredPayments, setFilteredPayments] = useState(null)
  const [refundReasonMap, setRefundReasonMap] = useState({})
  const [statusMsg, setStatusMsg] = useState({ type: '', text: '' })

  const displayList = filteredPayments ?? payments

  async function applyFilters() {
    try {
      const data = await orderService.adminListPayments(filters)
      setFilteredPayments(data)
    } catch (error) {
      setStatusMsg({
        type: 'error',
        text: extractApiErrors(error, 'Failed to filter transactions.').message,
      })
    }
  }

  async function handleRefund(tx) {
    setStatusMsg({ type: '', text: '' })
    try {
      await orderService.adminRefundPayment(
        tx.id,
        refundReasonMap[tx.id] || 'Refund processed by Platform Admin',
      )
      setStatusMsg({
        type: 'success',
        text: `Payment #${tx.id} (${tx.order_number}) marked REFUNDED.`,
      })
      setFilteredPayments(null)
      await onReload()
    } catch (error) {
      setStatusMsg({
        type: 'error',
        text: extractApiErrors(error, 'Could not process refund.').message,
      })
    }
  }

  return (
    <section className="panel-card">
      <div className="panel-title-row">
        <div>
          <h2>Platform Payment Transactions &amp; Refunds ({displayList.length})</h2>
          <p className="panel-subtitle">
            Monitor COD &amp; Razorpay payments, verify failures, and initiate eligible refunds cleanly.
          </p>
        </div>
        <div className="table-actions">
          <input
            type="text"
            className="inline-table-input"
            placeholder="Order # or customer..."
            value={filters.search}
            onChange={(e) => setFilters((p) => ({ ...p, search: e.target.value }))}
          />
          <select
            className="inline-table-input"
            value={filters.payment_method}
            onChange={(e) => setFilters((p) => ({ ...p, payment_method: e.target.value }))}
          >
            <option value="">All Methods</option>
            <option value="COD">COD</option>
            <option value="RAZORPAY">Razorpay</option>
          </select>
          <select
            className="inline-table-input"
            value={filters.status}
            onChange={(e) => setFilters((p) => ({ ...p, status: e.target.value }))}
          >
            <option value="">All Statuses</option>
            <option value="PAID">Paid</option>
            <option value="PENDING">Pending</option>
            <option value="FAILED">Failed</option>
            <option value="REFUNDED">Refunded</option>
          </select>
          <button type="button" className="btn btn-outline btn-sm" onClick={applyFilters}>
            Filter
          </button>
        </div>
      </div>

      {statusMsg.text && (
        <div
          className={`alert ${statusMsg.type === 'success' ? 'alert-success' : 'alert-error'}`}
          role="alert"
          style={{ marginTop: '0.75rem' }}
        >
          {statusMsg.text}
        </div>
      )}

      {displayList.length === 0 ? (
        <p className="muted-text" style={{ marginTop: '1rem' }}>No payment transactions match.</p>
      ) : (
        <div className="table-scroll" style={{ marginTop: '0.75rem' }}>
          <table className="users-table">
            <thead>
              <tr>
                <th>Order &amp; Customer</th>
                <th>Restaurant</th>
                <th>Method &amp; Gateway ID</th>
                <th>Amount</th>
                <th>Status</th>
                <th>Refund Action</th>
              </tr>
            </thead>
            <tbody>
              {displayList.map((tx) => (
                <tr key={tx.id}>
                  <td>
                    <strong>{tx.order_number}</strong>
                    <div className="table-subtext">
                      @{tx.customer_username || 'customer'} &bull;{' '}
                      {new Date(tx.created_at).toLocaleString()}
                    </div>
                  </td>
                  <td>{tx.restaurant_name}</td>
                  <td>
                    {tx.payment_method}
                    <div className="table-subtext">{tx.gateway_payment_id || '—'}</div>
                  </td>
                  <td>&#8377;{tx.amount}</td>
                  <td>
                    <span className={`status-pill ${tx.status === 'PAID' ? 'active' : 'inactive'}`}>
                      {tx.status}
                    </span>
                    {tx.failure_reason && (
                      <div className="table-subtext">{tx.failure_reason}</div>
                    )}
                  </td>
                  <td>
                    {tx.status === 'PAID' ? (
                      <div className="table-actions">
                        <input
                          type="text"
                          className="inline-table-input"
                          style={{ width: '130px' }}
                          placeholder="Refund reason"
                          value={refundReasonMap[tx.id] ?? ''}
                          onChange={(e) =>
                            setRefundReasonMap((p) => ({ ...p, [tx.id]: e.target.value }))
                          }
                        />
                        <button
                          type="button"
                          className="btn btn-outline btn-sm"
                          onClick={() => handleRefund(tx)}
                        >
                          Issue Refund
                        </button>
                      </div>
                    ) : (
                      <span className="table-subtext">N/A</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}
