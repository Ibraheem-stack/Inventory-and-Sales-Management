import { useEffect, useRef, useState } from 'react'
import { apiRequest } from '../services/api'

const SIZES = [
  ['1/0.44', '1.0', '5 A'],
  ['3/0.29', '1.55', '10 A'],
  ['3/0.36', '1.55', '15 A'],
  ['7/0.29', '2.5', '20 A'],
  ['7/0.36', '4.0', '28 A'],
  ['7/0.44', '6.0', '36 A'],
  ['7/0.52', '10.0', '43 A'],
  ['7/0.64', '16.0', '53 A'],
  ['19/0.44', '20', '60 A'],
]
const CONSTRUCTIONS = ['Bare Core', '2 Core Flat', '3 Core Round', '4 Core Round']
const COLOURS = ['Red', 'Black', 'White', 'Yellow', 'Green', 'Blue']
const CATALOGUE = {
  '1/0.44': ['5670', '13446', '24404', '32599'],
  '3/0.29': ['7083', '16911', '25878', '34026'],
  '3/0.36': ['10192', '25878', '37899', '50937'],
  '7/0.29': ['15333', '34229', '53243', '72260'],
  '7/0.36': ['21111', '48242', '76488', '102189'],
  '7/0.44': ['31222', '72012', '116101', '156701'],
  '7/0.52': ['51444', '109339', '171142', '228187'],
  '7/0.64': ['75778', '160049', '246526', '329603'],
  '19/0.44': ['101414', null, null, null],
}
const CONSTRUCTION_INDEX = {'Bare Core': 0, '2 Core Flat': 1, '3 Core Round': 2, '4 Core Round': 3}

function getCataloguePrice(strand, construction) {
  return CATALOGUE[strand]?.[CONSTRUCTION_INDEX[construction]] ?? null
}

const empty = { name: '1/0.44', strand_notation: '1/0.44', cable_size: '1.0', construction_type: 'Bare Core', colour: 'Red', current_rating: '5 A', catalogue_price: '5670', selling_price: '5670', purchase_cost: '', minimum_stock_threshold: 5, available_stock: 0 }

export default function Products() {
  const [products, setProducts] = useState([])
  const [form, setForm] = useState(empty)
  const [editing, setEditing] = useState(null)
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')
  const [priceNotice, setPriceNotice] = useState('')
  const [sellingPriceCustomized, setSellingPriceCustomized] = useState(false)
  const formRef = useRef(null)

  async function load() {
    try { setProducts(await apiRequest(`/inventory/products/?search=${encodeURIComponent(search)}`)) } catch (err) { setError(err.message) }
  }
  useEffect(() => { load() }, [])

  async function submit(event) {
    event.preventDefault()
    setError('')
    const payload = {
      ...form,
      catalogue_price: form.catalogue_price || null,
      selling_price: form.selling_price || null,
      purchase_cost: form.purchase_cost || null,
      apply_suggested_price: !sellingPriceCustomized,
    }
    try {
      if (editing) await apiRequest(`/inventory/products/${editing}/`, { method: 'PUT', body: JSON.stringify(payload) })
      else await apiRequest('/inventory/products/', { method: 'POST', body: JSON.stringify(payload) })
      setForm(empty); setEditing(null); setSellingPriceCustomized(false); setPriceNotice(''); await load()
    } catch (err) { setError(err.message) }
  }

  async function remove(id) {
    if (!window.confirm('Deactivate this product?')) return
    await apiRequest(`/inventory/products/${id}/`, { method: 'DELETE' })
    await load()
  }

  async function addStock(product) {
    const quantity = window.prompt('Coils received:', '1')
    if (!quantity) return
    try { await apiRequest(`/inventory/products/${product.id}/add_stock/`, { method: 'POST', body: JSON.stringify({ quantity }) }); await load() } catch (err) { setError(err.message) }
  }

  function edit(product) {
    setEditing(product.id)
    setForm({...product, catalogue_price: product.catalogue_price ?? '', purchase_cost: product.purchase_cost ?? '', selling_price: product.selling_price ?? ''})
    const customized = product.selling_price != null
      && product.catalogue_price != null
      && Number(product.selling_price) !== Number(product.catalogue_price)
    setSellingPriceCustomized(customized)
    setPriceNotice(customized ? 'Custom selling price is active.' : '')
    window.requestAnimationFrame(() => {
      formRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    })
  }

  function resetForm() {
    setEditing(null)
    setForm(empty)
    setSellingPriceCustomized(false)
    setPriceNotice('')
  }

  function applyCombination(strand, construction) {
    const suggested = getCataloguePrice(strand, construction)
    if (suggested == null) {
      if (sellingPriceCustomized) {
        setPriceNotice('No catalogue price exists for this combination. Your custom selling price is unchanged.')
      } else {
        setForm(current => ({...current, catalogue_price: '', selling_price: ''}))
        setPriceNotice('No catalogue price exists for this combination. Enter a manual selling price.')
      }
      return
    }

    if (sellingPriceCustomized) {
      const confirmed = window.confirm(`Use catalogue selling price Rs. ${Number(suggested).toLocaleString()} for this combination?`)
      if (!confirmed) {
        setPriceNotice(`No catalogue price was applied. Manual selling price Rs. ${Number(form.selling_price || 0).toLocaleString()} is kept.`)
        return
      }
      setSellingPriceCustomized(false)
    }

    setForm(current => ({...current, catalogue_price: suggested, selling_price: suggested}))
    setPriceNotice(`Suggested catalogue selling price applied: Rs. ${Number(suggested).toLocaleString()}.`)
  }

  function selectSize(strand) {
    const selected = SIZES.find(([value]) => value === strand)
    setForm(current => {
      const construction = current.construction_type
      return {
        ...current,
        strand_notation: strand,
        name: strand,
        cable_size: selected?.[1] || '',
        current_rating: selected?.[2] || '',
      }
    })
    const construction = form.construction_type
    applyCombination(strand, construction)
  }

  function selectConstruction(construction) {
    setForm(current => ({...current, construction_type: construction}))
    applyCombination(form.strand_notation, construction)
  }

  const money = value => value == null ? '-' : `Rs. ${Number(value).toLocaleString()}`
  return (
    <>
      <div className="page-header"><div><p>Catalogue & stock</p><h1>Products & Inventory</h1></div></div>
      {error && <div className="alert error">{error}</div>}
      <div className="panel-grid">
        <section className="card form-card product-form" ref={formRef}>
          <h2>{editing ? 'Edit Product' : 'Add Product'}</h2>
          <form onSubmit={submit}>
            <label>Cable Size (Strand)<select required value={form.strand_notation} onChange={e => selectSize(e.target.value)}>{SIZES.map(([strand, secondary]) => <option key={strand} value={strand}>{strand} — {secondary} mm²</option>)}</select></label>
            <div className="form-row">
              <label>Construction<select value={form.construction_type} onChange={e => selectConstruction(e.target.value)}>{CONSTRUCTIONS.map(value => <option key={value}>{value}</option>)}</select></label>
              <label>Colour<select value={form.colour} onChange={e => setForm({...form, colour: e.target.value})}>{COLOURS.map(value => <option key={value}>{value}</option>)}</select></label>
            </div>
            <div className="form-row"><label>Current Rating<input value={form.current_rating} onChange={e => setForm({...form, current_rating: e.target.value})} /></label><label>Catalogue Price<input type="number" min="0" value={form.catalogue_price} onChange={e => { setForm({...form, catalogue_price: e.target.value}); setSellingPriceCustomized(true); setPriceNotice('Catalogue price manually edited. Confirm before replacing it with a catalogue suggestion.') }} /></label></div>
            <div className="form-row"><label>Selling Price<input required type="number" min="0" value={form.selling_price} onChange={e => { setForm({...form, selling_price: e.target.value}); setSellingPriceCustomized(true); setPriceNotice('Custom selling price active. Construction changes will ask before replacing it.') }} /></label><label>Purchase Cost<input type="number" min="0" value={form.purchase_cost} onChange={e => setForm({...form, purchase_cost: e.target.value})} /></label></div>
            {priceNotice && <div className="alert success">{priceNotice}</div>}
            <label>Minimum Stock Threshold<input required type="number" min="0" value={form.minimum_stock_threshold} onChange={e => setForm({...form, minimum_stock_threshold: e.target.value})} /></label>
            <button className="primary">{editing ? 'Save Changes' : 'Add Product'}</button>
            {editing && <button type="button" className="secondary" onClick={resetForm}>Cancel</button>}
          </form>
        </section>
        <section className="card product-list-card">
          <div className="toolbar product-list-toolbar"><h2>All Products</h2><div><input placeholder="Search..." value={search} onChange={e => setSearch(e.target.value)} /><button className="secondary" onClick={load}>Search</button></div></div>
          <div className="table-wrap"><table><thead><tr><th>Product</th><th>Selling</th><th>Cost</th><th>Stock</th><th>Actions</th></tr></thead><tbody>{products.map(p => <tr key={p.id} className={p.low_stock ? 'row-warning' : ''}><td><strong>{p.strand_notation}</strong><br/><small>{p.cable_size} mm² | {p.construction_type} | {p.colour}</small></td><td>{money(p.selling_price)}</td><td>{money(p.purchase_cost)}</td><td>{p.available_stock}</td><td><button className="link" onClick={() => addStock(p)}>Receive</button><button className="link" onClick={() => edit(p)}>Edit</button><button className="link danger" onClick={() => remove(p.id)}>Deactivate</button></td></tr>)}</tbody></table></div>
        </section>
      </div>
    </>
  )
}
