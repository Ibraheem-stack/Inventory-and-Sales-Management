import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import backgroundImage from '../../assets/BACKGROUND.jpeg'

export default function Login() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const [form, setForm] = useState({ username: '', password: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  if (user) return <Navigate to="/" replace />

  async function submit(event) {
    event.preventDefault()
    setError('')
    setLoading(true)
    try {
      await login(form.username, form.password)
      navigate('/')
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      className="login-page"
      style={{ backgroundImage: `url(${backgroundImage})` }}
    >
      <form className="login-card" onSubmit={submit}>
        <div className="brand dark login-brand">SC <span>PAK CABLES</span></div>
        <h1>Inventory & Sales</h1>
        {error && <div className="alert error">{error}</div>}
        <label>Username<input required value={form.username} onChange={e => setForm({...form, username: e.target.value})} /></label>
        <label>Password<input required type="password" value={form.password} onChange={e => setForm({...form, password: e.target.value})} /></label>
        <button className="primary" disabled={loading}>{loading ? 'Signing in...' : 'Login'}</button>
      </form>
    </div>
  )
}
