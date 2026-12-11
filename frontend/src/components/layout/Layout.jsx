import { NavLink, Outlet, useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'

export default function Layout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()

  async function handleLogout() {
    await logout()
    navigate('/login')
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">SC <span>PAK CABLES</span></div>
        <nav>
          <NavLink to="/" end>Dashboard</NavLink>
          <NavLink to="/products">Products</NavLink>
          <NavLink to="/inventory">Inventory</NavLink>
          <NavLink to="/sales/new">New Sale</NavLink>
          <NavLink to="/sales">Sales History</NavLink>
          <NavLink to="/customers">Customers</NavLink>
          <NavLink to="/credit">Credit / Khata</NavLink>
          <NavLink to="/reports">Reports</NavLink>
        </nav>
        <button className="logout" onClick={handleLogout}>Logout {user?.username}</button>
      </aside>
      <main className="main-content">
        <Outlet />
      </main>
    </div>
  )
}
