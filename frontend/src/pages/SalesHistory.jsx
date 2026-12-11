import { useEffect, useState } from 'react'
import { apiRequest } from '../services/api'

export default function SalesHistory() {
  const [sales, setSales] = useState([])
  const [selected, setSelected] = useState(null)
  const [error, setError] = useState('')
  const [search, setSearch] = useState('')
  useEffect(() => { apiRequest('/sales/').then(setSales).catch(err => setError(err.message)) }, [])
  async function open(sale) { try { setSelected(await apiRequest(`/sales/${sale.id}/`)) } catch (err) { setError(err.message) } }
  async function deleteSale(sale) {
    if (!window.confirm(`Delete sale ${sale.bill_number}? This will restore sold stock and reverse linked payments.`)) return
    try {
      await apiRequest(`/sales/${sale.id}/`, { method: 'DELETE' })
      setSelected(null)
      setSales(await apiRequest('/sales/'))
      setError('')
    } catch (err) {
      setError(err.message)
    }
  }
  const normalizedSearch = search.trim().toLowerCase()
  const matchingSales = normalizedSearch
    ? sales.filter(sale => {
      const customerName = sale.customer?.full_name || ''
      const customerPhone = sale.customer?.phone || ''
      const walkInName = sale.walk_in_name || ''
      return (
        sale.bill_number?.toLowerCase().includes(normalizedSearch)
        || customerName.toLowerCase().includes(normalizedSearch)
        || customerPhone.toLowerCase().includes(normalizedSearch)
        || walkInName.toLowerCase().includes(normalizedSearch)
      )
    })
    : sales
  return <>
    <div className="page-header"><div><p>Transactions</p><h1>Sales History</h1></div></div>
    {error && <div className="alert error">{error}</div>}
    <section className="card">
      <div className="toolbar sales-history-toolbar">
        <h2>All Sales</h2>
        <div className="sales-search-control">
          <input
            type="search"
            placeholder="Search customer, phone, or invoice..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            aria-label="Search sales"
          />
          {search && (
            <button type="button" className="sales-search-clear" onClick={() => setSearch('')} aria-label="Clear sales search">X</button>
          )}
        </div>
      </div>
      <div className="table-wrap"><table><thead><tr><th>Bill</th><th>Customer</th><th>Subtotal</th><th>Discount</th><th>Total</th><th>Paid</th><th>Credit</th><th>Status</th><th>Date</th><th>Actions</th></tr></thead><tbody>{matchingSales.length ? matchingSales.map(s => { const paid = Number(s.amount_paid); const credit = Number(s.credit_amount); const status = credit <= 0 ? 'Paid' : paid > 0 ? 'Partially Paid' : 'Unpaid'; return <tr key={s.id}><td><button className="link" onClick={() => open(s)}>{s.bill_number}</button></td><td>{s.customer?.full_name || s.walk_in_name}</td><td>Rs. {Number(s.subtotal).toLocaleString()}</td><td>{Number(s.discount_percentage).toLocaleString()}% / Rs. {Number(s.discount).toLocaleString()}</td><td>Rs. {Number(s.total).toLocaleString()}</td><td>Rs. {paid.toLocaleString()}</td><td>Rs. {credit.toLocaleString()}</td><td>{status}</td><td>{new Date(s.created_at).toLocaleString()}</td><td><button type="button" className="link danger" onClick={() => deleteSale(s)}>Delete</button></td></tr> }) : <tr><td colSpan="10" className="no-sales-found">No sales found</td></tr>}</tbody></table></div>
    </section>
    {selected && <section className="card bill-details printable-bill"><div className="bill-toolbar"><h2>{selected.bill_number}</h2><button className="secondary no-print" type="button" onClick={() => window.print()}>Print Bill</button></div><div className="bill-customer"><b>Customer:</b> {selected.customer?.full_name || selected.walk_in_name}</div>{selected.items.map((i,n) => <div className="bill-item" key={n}><strong>{i.product_name}</strong><span>{i.product_variant}</span><span>{i.quantity} x Rs. {Number(i.unit_price).toLocaleString()}</span><b>Rs. {Number(i.line_total).toLocaleString()}</b></div>)}<div className="bill-totals"><div><span>Subtotal</span><b>Rs. {Number(selected.subtotal).toLocaleString()}</b></div><div><span>Discount ({Number(selected.discount_percentage).toLocaleString()}%)</span><b>Rs. {Number(selected.discount).toLocaleString()}</b></div><div><span>Final Payable</span><b>Rs. {Number(selected.total).toLocaleString()}</b></div><div><span>Paid</span><b>Rs. {Number(selected.amount_paid).toLocaleString()}</b></div><div><span>Remaining Credit</span><b>Rs. {Number(selected.credit_amount).toLocaleString()}</b></div></div></section>}
  </>
}
