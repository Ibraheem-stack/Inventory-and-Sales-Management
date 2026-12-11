import { useEffect, useState } from 'react'
import { apiRequest } from '../services/api'

export default function Customers() {
  const [customers, setCustomers] = useState([])
  const [form, setForm] = useState({ full_name: '', phone: '', address: '', notes: '' })
  const [search, setSearch] = useState('')
  const [error, setError] = useState('')
  async function load() { try { setCustomers(await apiRequest(`/customers/?search=${encodeURIComponent(search)}`)) } catch (err) { setError(err.message) } }
  useEffect(() => { load() }, [])

  async function submit(event) {
    event.preventDefault()
    setError('')
    try { await apiRequest('/customers/', { method: 'POST', body: JSON.stringify(form) }); setForm({full_name:'', phone:'', address:'', notes:''}); await load() } catch (err) { setError(err.message) }
  }

  return <>
    <div className="page-header"><div><p>Accounts</p><h1>Customers</h1></div></div>
    {error && <div className="alert error">{error}</div>}
    <div className="panel-grid">
      <section className="card form-card"><h2>Add Customer</h2><form onSubmit={submit}>
        <label>Full Name<input required value={form.full_name} onChange={e => setForm({...form, full_name:e.target.value})}/></label>
        <label>Phone Number<input required value={form.phone} onChange={e => setForm({...form, phone:e.target.value})}/></label>
        <label>Address<textarea value={form.address} onChange={e => setForm({...form, address:e.target.value})}/></label>
        <label>Notes<textarea value={form.notes} onChange={e => setForm({...form, notes:e.target.value})}/></label>
        <button className="primary">Add Customer</button>
      </form></section>
      <section className="card"><div className="toolbar"><h2>Customer Records</h2><div><input placeholder="Search..." value={search} onChange={e => setSearch(e.target.value)}/><button className="secondary" onClick={load}>Search</button></div></div>
        <div className="table-wrap"><table><thead><tr><th>Name</th><th>Phone</th><th>Address</th><th>Created</th></tr></thead><tbody>{customers.map(c => <tr key={c.id}><td><strong>{c.full_name}</strong></td><td>{c.phone}</td><td>{c.address || '-'}</td><td>{new Date(c.created_at).toLocaleDateString()}</td></tr>)}</tbody></table></div>
      </section>
    </div>
  </>
}
