import { useEffect, useState } from 'react'
import { apiRequest } from '../services/api'

export default function Reports() {
  const [filters, setFilters] = useState({start:'', end:''})
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  async function load() { const query = new URLSearchParams(Object.fromEntries(Object.entries(filters).filter(([,v]) => v))).toString(); try { setData(await apiRequest(`/reports/${query ? `?${query}` : ''}`)) } catch (err) { setError(err.message) } }
  useEffect(() => { load() }, [])
  const money = value => `Rs. ${Number(value || 0).toLocaleString()}`
  return <>
    <div className="page-header"><div><p>Business analysis</p><h1>Sales Reports</h1></div></div>
    {error && <div className="alert error">{error}</div>}
    <section className="card toolbar"><div className="filter-row"><label>Start<input type="date" value={filters.start} onChange={e => setFilters({...filters,start:e.target.value})}/></label><label>End<input type="date" value={filters.end} onChange={e => setFilters({...filters,end:e.target.value})}/></label><button className="primary" onClick={load}>Filter</button></div></section>
    {data && <><div className="stat-grid"><div className="stat-card"><span>Total Bills</span><strong>{data.total_bills}</strong></div><div className="stat-card"><span>Total Sales</span><strong>{money(data.total_sales)}</strong></div><div className="stat-card"><span>Total Discounts</span><strong>{money(data.total_discount)}</strong></div><div className="stat-card"><span>Cash Received</span><strong>{money(data.cash_received)}</strong></div><div className="stat-card"><span>Outstanding</span><strong>{money(data.total_outstanding_credit)}</strong></div><div className="stat-card"><span>Profit</span><strong>{data.profit === null ? 'Unavailable' : money(data.profit)}</strong></div></div><section className="card"><h2>Product-wise Sales</h2><div className="table-wrap"><table><thead><tr><th>Product</th><th>Quantity</th><th>Sales</th></tr></thead><tbody>{data.product_sales.map((row,i) => <tr key={i}><td>{row.product}</td><td>{row.quantity}</td><td>{money(row.sales)}</td></tr>)}</tbody></table></div></section></>}
  </>
}
