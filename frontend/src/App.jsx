import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './context/AuthContext'
import ProtectedRoute from './routes/ProtectedRoute'
import Layout from './components/layout/Layout'
import Login from './pages/auth/Login'
import Dashboard from './pages/Dashboard'
import Products from './pages/Products'
import NewSale from './pages/NewSale'
import SalesHistory from './pages/SalesHistory'
import Customers from './pages/Customers'
import CreditManagement from './pages/CreditManagement'
import Reports from './pages/Reports'
import NotFound from './pages/NotFound'
import InvoicePrint from './pages/InvoicePrint'

export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/sales/:saleId/print" element={<ProtectedRoute><InvoicePrint /></ProtectedRoute>} />
          <Route element={<ProtectedRoute><Layout /></ProtectedRoute>}>
            <Route path="/" element={<Dashboard />} />
            <Route path="/products" element={<Products />} />
            <Route path="/inventory" element={<Products />} />
            <Route path="/sales/new" element={<NewSale />} />
            <Route path="/sales" element={<SalesHistory />} />
            <Route path="/customers" element={<Customers />} />
            <Route path="/credit" element={<CreditManagement />} />
            <Route path="/reports" element={<Reports />} />
          </Route>
          <Route path="/dashboard" element={<Navigate to="/" replace />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
