import { useEffect, useState } from 'react'
import { apiRequest } from '../services/api'

const SIZES = [
  ['1/0.44', '1.0 mm²'],
  ['3/0.29', '1.55 mm²'],
  ['3/0.36', '1.55 mm²'],
  ['7/0.29', '2.5 mm²'],
  ['7/0.36', '4.0 mm²'],
  ['7/0.44', '6.0 mm²'],
  ['7/0.52', '10.0 mm²'],
  ['7/0.64', '16.0 mm²'],
  ['19/0.44', '20 mm²'],
]
const CONSTRUCTIONS = ['Bare Core', '2 Core Flat', '3 Core Round', '4 Core Round']
const COLOURS = ['Red', 'Black', 'White', 'Yellow', 'Green', 'Blue']

export default function NewSale() {
  const [products, setProducts] = useState([])
  const [customers, setCustomers] = useState([])
  const [customer, setCustomer] = useState('')
  const [customerName, setCustomerName] = useState('')
  const [customerPhone, setCustomerPhone] = useState('')
  const [customerAddress, setCustomerAddress] = useState('')
  const [walkInName, setWalkInName] = useState('Walk-in Customer')
  const [items, setItems] = useState([])
  const [paymentType, setPaymentType] = useState('cash')
  const [paymentAmount, setPaymentAmount] = useState('')
  const [discountPercentage, setDiscountPercentage] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [selectedSize, setSelectedSize] = useState('')
  const [selectedConstruction, setSelectedConstruction] = useState('')
  const [selectedColour, setSelectedColour] = useState('')
  useEffect(() => {
    apiRequest('/inventory/products/').then(setProducts).catch(err => setError(err.message))
    apiRequest('/customers/').then(setCustomers).catch(err => setError(err.message))
  }, [])

  function addItem(product) {
    setItems(current => {
      const found = current.find(i => i.product === product.id)
      return found ? current.map(i => i.product === product.id ? {...i, quantity: i.quantity + 1} : i) : [...current, { product: product.id, name: product.strand_notation, variant: `${product.strand_notation} | ${product.cable_size} mm² | ${product.construction_type} | ${product.colour}`, price: Number(product.selling_price), quantity: 1 }]
    })
  }
  const subtotal = items.reduce((sum, item) => sum + item.price * item.quantity, 0)
  const parsedDiscountPercentage = Number(discountPercentage || 0)
  const discountAmount = Math.round((subtotal * parsedDiscountPercentage / 100 + Number.EPSILON) * 100) / 100
  const total = Math.max(Math.round((subtotal - discountAmount + Number.EPSILON) * 100) / 100, 0)
  const paid = paymentType === 'cash' ? total : paymentType === 'credit' ? 0 : Number(paymentAmount || 0)
  const remainingBalance = Math.max(Math.round((total - paid + Number.EPSILON) * 100) / 100, 0)
  const possibleCustomers = customers.filter(existing => {
    const phoneDigits = digits => (digits || '').replace(/\D/g, '')
    const typedPhone = phoneDigits(customerPhone)
    const existingPhone = phoneDigits(existing.phone)
    const nameMatches = customerName.trim()
      && existing.full_name?.toLowerCase().includes(customerName.trim().toLowerCase())
    const phoneMatches = typedPhone && existingPhone === typedPhone
    return nameMatches || phoneMatches
  })

  function selectExistingCustomer(existing) {
    setCustomer(String(existing.id))
    setCustomerName(existing.full_name)
    setCustomerPhone(existing.phone)
    setCustomerAddress(existing.address || '')
  }

  function changeInlinePhone(value) {
    setCustomerPhone(value)
    const typedDigits = value.replace(/\D/g, '')
    if (typedDigits.length >= 7) {
      const match = customers.find(existing =>
        existing.phone.replace(/\D/g, '') === typedDigits
      )
      if (match && (!customerName.trim()
        || match.full_name.trim().toLowerCase() === customerName.trim().toLowerCase())) {
        selectExistingCustomer(match)
      } else if (match) {
        setCustomer('')
      }
    } else {
      setCustomer('')
    }
  }

  function changeDiscountPercentage(value) {
    if (value === '') {
      setDiscountPercentage('')
      return
    }
    const number = Number(value)
    if (!Number.isFinite(number)) return
    setDiscountPercentage(String(Math.min(100, Math.max(0, number))))
  }

  async function submit(event) {
    event.preventEvent?.()
    event.preventDefault()
    setError(''); setMessage('')
    try {
      const isCreditSale = paymentType === 'partial' || paymentType === 'credit'
      if (isCreditSale) {
        const phoneDigits = (customerPhone || '').replace(/\D/g, '')
        if (!customerName.trim()) throw new Error('Customer name is required.')
        if (phoneDigits.length < 7) throw new Error('A valid phone number is required.')
      }
      if (Number(paymentAmount || 0) < 0) throw new Error('Payment amount cannot be negative.')
      if (paymentType === 'partial' && Number(paymentAmount || 0) > total) throw new Error('Payment amount cannot exceed the final bill.')
      const result = await apiRequest('/sales/', { method: 'POST', body: JSON.stringify({
        customer: customer || null, walk_in_name: walkInName, payment_type: paymentType,
        customer_name: customerName, customer_phone: customerPhone, customer_address: customerAddress,
        payment_amount: paymentType === 'credit' ? 0 : paymentAmount || 0,
        discount_percentage: discountPercentage || 0, items,
      })})
      setMessage(`Sale ${result.bill_number} saved successfully.`)
      setItems([]); setPaymentAmount(''); setDiscountPercentage('')
      setCustomer(''); setCustomerName(''); setCustomerPhone(''); setCustomerAddress('')
    } catch (err) { setError(err.message) }
  }

  return (
    <>
      <div className="page-header"><div><p>Billing</p><h1>New Sale</h1></div></div>
      {error && <div className="alert error">{error}</div>}
      {message && <div className="alert success">{message}</div>}
      <div className="sale-layout">
        <section className="card">
          <h2>Select Products</h2>
          <div className="form-row">
            <label>Cable Size<select value={selectedSize} onChange={e => setSelectedSize(e.target.value)}><option value="">All strand sizes</option>{SIZES.map(([strand, secondary]) => <option key={strand} value={strand}>{strand} — {secondary}</option>)}</select></label>
            <label>Construction<select value={selectedConstruction} onChange={e => setSelectedConstruction(e.target.value)}><option value="">All constructions</option>{CONSTRUCTIONS.map(value => <option key={value}>{value}</option>)}</select></label>
          </div>
          <label>Colour<select value={selectedColour} onChange={e => setSelectedColour(e.target.value)}><option value="">All colours</option>{COLOURS.map(value => <option key={value}>{value}</option>)}</select></label>
          <div className="product-grid">{products.filter(p => p.available_stock > 0 && p.selling_price != null).filter(p => !selectedSize || p.strand_notation === selectedSize).filter(p => !selectedConstruction || p.construction_type === selectedConstruction).filter(p => !selectedColour || p.colour === selectedColour).map(p => <button type="button" className="product-picker" key={p.id} onClick={() => addItem(p)}><strong>{p.strand_notation}</strong><span>{p.cable_size} mm² | {p.construction_type} | {p.colour}</span><b>Rs. {Number(p.selling_price).toLocaleString()} / coil</b></button>)}</div>
        </section>
        <form className="card bill-card" onSubmit={submit}>
          <h2>Bill Summary</h2>
          <label>Existing Customer<select value={customer} onChange={e => {
            const selected = customers.find(c => String(c.id) === e.target.value)
            if (selected) selectExistingCustomer(selected)
            else {
              setCustomer('')
              if (paymentType === 'cash') setCustomerName('')
            }
          }}><option value="">Walk-in Customer / New Customer</option>{customers.map(c => <option value={c.id} key={c.id}>{c.full_name} - {c.phone}</option>)}</select></label>
          {(paymentType === 'partial' || paymentType === 'credit') && (
            <div className="form-row">
              <label>Customer Name *<input required value={customerName} onChange={e => setCustomerName(e.target.value)} placeholder="Customer name" /></label>
              <label>Phone Number *<input required value={customerPhone} onChange={e => changeInlinePhone(e.target.value)} placeholder="03XX XXXXXXX" /></label>
              <label>Address<textarea value={customerAddress} onChange={e => setCustomerAddress(e.target.value)} placeholder="Optional address" /></label>
            </div>
          )}
          {paymentType === 'cash' && !customer && <label>Walk-in Name<input value={walkInName} onChange={e => setWalkInName(e.target.value)} /></label>}
          {possibleCustomers.length > 0 && (
            <div className="possible-customer-box">
              <strong>Possible existing customer:</strong>
              {possibleCustomers.map(existing => (
                <button type="button" className="secondary" key={existing.id} onClick={() => selectExistingCustomer(existing)}>
                  Use {existing.full_name} — {existing.phone}
                </button>
              ))}
            </div>
          )}
          <div className="bill-items">{items.map((item, index) => <div className="bill-item" key={item.product}><div><strong>{item.name}</strong><small>{item.variant}</small></div><input aria-label="Quantity" type="number" min="1" value={item.quantity} onChange={e => setItems(items.map((i, n) => n === index ? {...i, quantity: Number(e.target.value)} : i))}/><b>Rs. {(item.price * item.quantity).toLocaleString()}</b><button type="button" className="link danger" onClick={() => setItems(items.filter((_, n) => n !== index))}>Remove</button></div>)}</div>
          <label>Discount Percentage
            <div className="percentage-input">
              <input
                type="number"
                min="0"
                max="100"
                step="0.01"
                value={discountPercentage}
                onChange={e => changeDiscountPercentage(e.target.value)}
                aria-label="Discount percentage"
              />
              <span>%</span>
            </div>
          </label>
          <label>Payment Type<select value={paymentType} onChange={e => {
            setPaymentType(e.target.value)
            if (e.target.value === 'credit') setPaymentAmount('0')
          }}><option value="cash">Full Cash</option><option value="partial">Partial Payment</option><option value="credit">Full Udhaar (Credit)</option></select></label>
          {paymentType === 'partial' && <label>Amount Paid<input type="number" min="0" max={total} step="0.01" value={paymentAmount} onChange={e => setPaymentAmount(e.target.value)} /></label>}
          <div className="bill-totals">
            <div><span>Subtotal</span><b>Rs. {subtotal.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}</b></div>
            <div><span>Discount ({discountPercentage || 0}%)</span><b>Rs. {discountAmount.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}</b></div>
            <div><span>Final Payable</span><b>Rs. {total.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}</b></div>
            <div><span>Paid</span><b>Rs. {paid.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}</b></div>
            <div className="credit-row"><span>Remaining Balance</span><b>Rs. {remainingBalance.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}</b></div>
          </div>
          <button className="primary" disabled={!items.length}>Save Sale</button>
        </form>
      </div>
    </>
  )
}
