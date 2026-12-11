import { useEffect, useState } from 'react'
import { apiRequest } from '../services/api'

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => {
    apiRequest('/dashboard/').then(setData).catch(err => setError(err.message))
  }, [])
  const money = value => new Intl.NumberFormat('en-PK', { style: 'currency', currency: 'PKR', maximumFractionDigits: 0 }).format(value || 0)
  if (error) return <div className="alert error">{error}</div>
  if (!data) return <div>Loading dashboard...</div>

  const cards = [
    ['Total Products', data.total_products],
    ['Stock Units', data.total_stock_units],
    ['Low Stock', data.low_stock_products],
    ['Out of Stock', data.out_of_stock_products],
    ['Today Sales', money(data.today_sales)],
    ['Monthly Sales', money(data.monthly_sales)],
    ['Money Received', money(data.total_money_received)],
    ['Outstanding Credit', money(data.outstanding_credit)],
  ]

  return (
    <>
      <div className="page-header"><div><p>Overview</p><h1>Dashboard</h1></div></div>
      <div className="stat-grid">{cards.map(([label, value]) => <div className="stat-card" key={label}><span>{label}</span><strong>{value}</strong></div>)}</div>
      <div className="panel-grid">
        <section className="card"><h2>Recent Sales</h2>
          <div className="table-wrap"><table><thead><tr><th>Bill</th><th>Total</th><th>Date</th></tr></thead><tbody>{data.recent_sales.map(s => <tr key={s.id}><td>{s.bill_number}</td><td>{money(s.total)}</td><td>{new Date(s.created_at).toLocaleString()}</td></tr>)}</tbody></table></div>
        </section>
        <section className="card"><h2>Low Stock</h2>
          {data.low_stock.map(p => <div className="list-row" key={p.id}><span><strong>{p.strand_notation}</strong> | {p.cable_size} mm² | {p.construction_type} | {p.colour}</span><strong className="warning">{p.available_stock} coils</strong></div>)}
        </section>
      </div>
      <div className="card profit">Estimated Profit: <strong>{data.estimated_profit === null ? 'Unavailable - purchase cost missing' : money(data.estimated_profit)}</strong></div>
    </>
  )
}
