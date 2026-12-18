import { platformService } from '../../services/platformService'

export function AdminOverviewPanel({
  report,
  period,
  onPeriodChange,
  dateRange,
  onDateRangeChange,
  onRefresh,
  isExporting,
  onDownloadCsv,
  isReportsMode = false,
}) {
  const kpis = report?.kpis || {}
  const trend = report?.sales_trend || []
  const maxRevenue = Math.max(...trend.map((d) => Number(d.revenue) || 1), 1)

  return (
    <div className="menu-workspace-stack">
      <section className="panel-card">
        <div className="panel-title-row">
          <div>
            <h2>{isReportsMode ? 'Platform Reports & CSV Exports' : 'Marketplace Live Overview'}</h2>
            <p className="panel-subtitle">
              Real-time PostgreSQL metrics across customers, restaurants, riders, orders, commissions, and support.
            </p>
          </div>
          <div className="table-actions">
            <select
              className="inline-table-input"
              value={period}
              onChange={(e) => onPeriodChange(e.target.value)}
              aria-label="Report period"
            >
              <option value="daily">Daily</option>
              <option value="weekly">Weekly (7d)</option>
              <option value="monthly">Monthly Trend</option>
            </select>
            <input
              type="date"
              className="inline-table-input"
              value={dateRange.start_date}
              onChange={(e) =>
                onDateRangeChange((prev) => ({ ...prev, start_date: e.target.value }))
              }
              aria-label="Start date"
            />
            <input
              type="date"
              className="inline-table-input"
              value={dateRange.end_date}
              onChange={(e) =>
                onDateRangeChange((prev) => ({ ...prev, end_date: e.target.value }))
              }
              aria-label="End date"
            />
            <button type="button" className="btn btn-outline btn-sm" onClick={onRefresh}>
              Apply
            </button>
          </div>
        </div>

        {isReportsMode && (
          <div className="hero-actions" style={{ marginTop: '0.75rem', flexWrap: 'wrap' }}>
            {[
              { id: 'orders', label: 'Export Orders CSV' },
              { id: 'restaurants', label: 'Export Restaurants CSV' },
              { id: 'delivery', label: 'Export Delivery CSV' },
              { id: 'payments', label: 'Export Payments CSV' },
              { id: 'coupons', label: 'Export Coupons CSV' },
            ].map((btn) => (
              <button
                key={btn.id}
                type="button"
                className="btn btn-outline btn-sm"
                disabled={isExporting}
                onClick={() => onDownloadCsv(btn.id)}
              >
                {btn.label}
              </button>
            ))}
          </div>
        )}
      </section>

      <div className="stats-cards-row">
        <div className="panel-card mini-stat-card">
          <span className="stat-label">Total Revenue</span>
          <strong>&#8377;{kpis.total_sales ?? '0.00'}</strong>
          <small>Today: &#8377;{kpis.today_sales ?? '0.00'}</small>
        </div>
        <div className="panel-card mini-stat-card">
          <span className="stat-label">Platform Commission</span>
          <strong className="text-success">&#8377;{kpis.estimated_commission ?? '0.00'}</strong>
          <small>Pending rest. payout: &#8377;{kpis.pending_restaurant_settlements ?? '0.00'}</small>
        </div>
        <div className="panel-card mini-stat-card">
          <span className="stat-label">Orders ({kpis.today_orders ?? 0} today)</span>
          <strong>{kpis.total_orders ?? 0} total</strong>
          <small>
            {kpis.completed_orders ?? 0} delivered &bull; {kpis.pending_orders ?? 0} active &bull;{' '}
            {kpis.cancelled_orders ?? 0} cancelled
          </small>
        </div>
        <div className="panel-card mini-stat-card">
          <span className="stat-label">Restaurants</span>
          <strong>{kpis.total_restaurants ?? 0} total</strong>
          <small>
            {kpis.approved_restaurants ?? 0} approved &bull; {kpis.pending_restaurants ?? 0} pending &bull;{' '}
            {kpis.suspended_restaurants ?? 0} suspended
          </small>
        </div>
        <div className="panel-card mini-stat-card">
          <span className="stat-label">Delivery Fleet</span>
          <strong>{kpis.total_delivery_partners ?? 0} riders</strong>
          <small>
            {kpis.active_delivery_partners ?? 0} online &bull;{' '}
            {kpis.pending_delivery_applications ?? 0} pending KYC &bull; &#8377;
            {kpis.pending_delivery_settlements ?? '0.00'} due
          </small>
        </div>
        <div className="panel-card mini-stat-card">
          <span className="stat-label">Customers &amp; Support</span>
          <strong>{kpis.total_customers ?? 0} customers</strong>
          <small>{kpis.open_complaints ?? 0} open support tickets</small>
        </div>
      </div>

      <div className="two-column-grid">
        <section className="panel-card">
          <h2>Revenue &amp; Order Trend ({period})</h2>
          {trend.length === 0 ? (
            <p className="muted-text">No order data for the selected range.</p>
          ) : (
            <div className="trend-bars-list">
              {trend.map((row) => {
                const widthPct = Math.round(((Number(row.revenue) || 0) / maxRevenue) * 100)
                return (
                  <div key={row.date} className="trend-bar-row">
                    <span>{row.date}</span>
                    <div className="trend-bar-track">
                      <div className="trend-bar-fill" style={{ width: `${widthPct}%` }} />
                    </div>
                    <strong>
                      &#8377;{row.revenue} ({row.orders})
                    </strong>
                  </div>
                )
              })}
            </div>
          )}
        </section>

        <section className="panel-card">
          <h2>Payment &amp; Coupon Summary</h2>
          <div className="summary-lines" style={{ marginBottom: '1rem' }}>
            <div className="summary-line">
              <span>Collected Paid Payments</span>
              <strong>&#8377;{report?.payment_summary?.paid_total ?? '0.00'}</strong>
            </div>
            <div className="summary-line">
              <span>Refunded Total</span>
              <strong>&#8377;{report?.payment_summary?.refunded_total ?? '0.00'}</strong>
            </div>
            <div className="summary-line">
              <span>Failed Transactions</span>
              <strong>{report?.payment_summary?.failed_count ?? 0}</strong>
            </div>
            <div className="summary-line">
              <span>COD vs Online Orders</span>
              <strong>
                {report?.payment_summary?.cod_orders ?? 0} COD /{' '}
                {report?.payment_summary?.online_orders ?? 0} Online
              </strong>
            </div>
          </div>

          <h3>Coupon Performance</h3>
          {!report?.coupon_performance?.length ? (
            <p className="muted-text">No coupons configured yet.</p>
          ) : (
            <div className="table-scroll">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>Code</th>
                    <th>Uses</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {report.coupon_performance.map((c) => (
                    <tr key={c.code}>
                      <td>
                        <strong>{c.code}</strong>
                        <div className="table-subtext">{c.title}</div>
                      </td>
                      <td>
                        {c.used_count}
                        {c.usage_limit ? ` / ${c.usage_limit}` : ''}
                      </td>
                      <td>
                        <span className={`status-pill ${c.is_active ? 'active' : 'inactive'}`}>
                          {c.is_active ? 'Active' : 'Paused'}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      <div className="two-column-grid">
        <section className="panel-card">
          <h2>Top Restaurant Performance</h2>
          {!report?.restaurant_performance?.length ? (
            <p className="muted-text">No valid orders recorded yet.</p>
          ) : (
            <div className="table-scroll">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>Restaurant</th>
                    <th>Orders</th>
                    <th>Gross Sales</th>
                  </tr>
                </thead>
                <tbody>
                  {report.restaurant_performance.map((r) => (
                    <tr key={r.restaurant_id}>
                      <td>
                        <strong>{r.name}</strong>
                        <div className="table-subtext">{r.city}</div>
                      </td>
                      <td>{r.orders_count}</td>
                      <td>&#8377;{r.gross_revenue}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>

        <section className="panel-card">
          <h2>Top Delivery Partner Performance</h2>
          {!report?.delivery_performance?.length ? (
            <p className="muted-text">No completed deliveries yet.</p>
          ) : (
            <div className="table-scroll">
              <table className="users-table">
                <thead>
                  <tr>
                    <th>Rider</th>
                    <th>Completed</th>
                    <th>Earned</th>
                  </tr>
                </thead>
                <tbody>
                  {report.delivery_performance.map((d) => (
                    <tr key={d.partner_id}>
                      <td>
                        <strong>@{d.username}</strong>
                      </td>
                      <td>{d.completed_count}</td>
                      <td>&#8377;{d.total_earnings}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>

      <section className="panel-card">
        <h2>Best-Selling Dishes</h2>
        {!report?.best_selling_products?.length ? (
          <p className="muted-text">No delivered dishes recorded yet.</p>
        ) : (
          <div className="table-scroll">
            <table className="users-table">
              <thead>
                <tr>
                  <th>Dish</th>
                  <th>Restaurant</th>
                  <th>Quantity Sold</th>
                  <th>Revenue</th>
                </tr>
              </thead>
              <tbody>
                {report.best_selling_products.map((prod, idx) => (
                  <tr key={`${prod.name}-${idx}`}>
                    <td><strong>{prod.name}</strong></td>
                    <td>{prod.restaurant_name}</td>
                    <td>{prod.quantity_sold}</td>
                    <td>&#8377;{prod.revenue}</td>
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
