import { useEffect, useState } from 'react'
import { apiRequest } from '../services/api'

export default function CreditManagement() {
  const [rows, setRows] = useState([])
  const [selected, setSelected] = useState(null)
  const [ledger, setLedger] = useState(null)
  const [amount, setAmount] = useState('')
  const [method, setMethod] = useState('cash')
  const [notes, setNotes] = useState('')
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  async function load() { try { setRows(await apiRequest('/customers/credit/')) } catch (err) { setError(err.message) } }
  useEffect(() => { load() }, [])

  async function openLedger(row) {
    setSelected(row)
    try { setLedger(await apiRequest(`/customers/${row.id}/ledger/`)); setError('') } catch (err) { setError(err.message) }
  }
  async function receivePayment(event) {
    event.preventDefault(); setError(''); setMessage('')
    try {
      const result = await apiRequest('/sales/payments/', { method: 'POST', body: JSON.stringify({customer:selected.id, amount, method, notes}) })
      setMessage(`Payment received. Remaining: Rs. ${Number(result.outstanding).toLocaleString()}`)
      setAmount(''); setNotes(''); await load(); await openLedger(selected)
    } catch (err) { setError(err.message) }
  }
  async function deleteCreditSale(event) {
    if (!window.confirm(`Delete sale ${event.bill_number}? This restores stock and reverses payments linked to this sale.`)) return
    try {
      await apiRequest(`/sales/${event.id}/`, { method: 'DELETE' })
      await load()
      await openLedger(selected)
      setMessage('Credit/sale entry deleted and balances recalculated.')
    } catch (err) { setError(err.message) }
  }
  async function deletePayment(event) {
    if (!window.confirm('Delete this payment record? The customer balance will be recalculated.')) return
    try {
      await apiRequest(`/sales/payments/${event.id}/reverse/`, {
        method: 'POST',
        body: JSON.stringify({ reason: 'Deleted from Customer Khata' }),
      })
      await load()
      await openLedger(selected)
      setMessage('Payment deleted and outstanding balance recalculated.')
    } catch (err) { setError(err.message) }
  }
  const money = value => `Rs. ${Number(value || 0).toLocaleString()}`
  return <>
    <div className="page-header"><div><p>Khata</p><h1>Credit Management</h1></div></div>
    {error && <div className="alert error">{error}</div>}
    {message && <div className="alert success">{message}</div>}
    <section className="card"><div className="table-wrap"><table><thead><tr><th>Customer</th><th>Total Purchases</th><th>Total Paid</th><th>Remaining Credit</th></tr></thead><tbody>{rows.map(r => <tr key={r.id}><td><strong>{r.full_name}</strong><br/><small>{r.phone}</small></td><td>{money(r.total_purchases)}</td><td>{money(r.total_paid)}</td><td><button className="credit-button" onClick={() => openLedger(r)}>{money(r.outstanding)}</button></td></tr>)}</tbody></table></div></section>
    {ledger && <section className="card ledger"><h2>{ledger.customer.full_name} - Ledger</h2><div className="ledger-summary"><span>Purchases <strong>{money(ledger.total_purchases)}</strong></span><span>Payments <strong>{money(ledger.total_payments)}</strong></span><span>Outstanding <strong className="danger-text">{money(ledger.outstanding)}</strong></span></div>
      <form className="payment-form" onSubmit={receivePayment}><h3>Receive Payment</h3><input required type="number" min="1" max={Number(ledger.outstanding)} step="0.01" placeholder={`Amount (max ${money(ledger.outstanding)})`} value={amount} onChange={e => setAmount(e.target.value)}/><select value={method} onChange={e => setMethod(e.target.value)}><option value="cash">Cash</option><option value="bank">Bank</option><option value="mobile">Mobile Wallet</option><option value="other">Other</option></select><input type="text" placeholder="Optional payment note" value={notes} onChange={e => setNotes(e.target.value)}/><button className="success-button" disabled={Number(ledger.outstanding) <= 0}>Receive</button></form>
      <div className="timeline">{ledger.ledger.map((event, i) => event.type === 'purchase' ? <div className="timeline-event" key={i}><div className="timeline-date">{new Date(event.date).toLocaleString()}</div><div className="timeline-heading"><b>SALE {event.bill_number}</b><button type="button" className="link danger" onClick={() => deleteCreditSale(event)}>Delete</button></div>{event.items.map((item,n) => <div key={n}><strong>{item.product_name}</strong>{item.product_variant && <><br/><small>{item.product_variant}</small></>}<br/>Quantity: {item.quantity} | Line total: {money(item.line_total)}</div>)}<div>Subtotal: {money(event.subtotal)} | Discount: {Number(event.discount_percentage || 0).toLocaleString()}% ({money(event.discount)})</div><div>Debit: {money(event.debit)} | Credit: {money(event.credit)} | Running balance: {money(event.balance_after)}</div></div> : <div className="timeline-event payment-event" key={i}><div className="timeline-date">{new Date(event.date).toLocaleString()}</div><div className="timeline-heading"><b>PAYMENT {event.bill_number !== '-' ? `- ${event.bill_number}` : ''}</b><button type="button" className="link danger" onClick={() => deletePayment(event)}>Delete</button></div><div>{event.description || 'Payment received'} | {event.method}{event.notes ? ` | ${event.notes}` : ''}</div><div>Debit: {money(event.debit)} | Credit: {money(event.credit)} | Running balance: {money(event.balance_after)}</div></div>)}</div>
    </section>}
  </>
}
