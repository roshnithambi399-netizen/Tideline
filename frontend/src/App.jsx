import { Routes, Route, Navigate, useLocation } from 'react-router-dom'
import { useAuth } from './auth'
import Layout from './Layout'
import Landing from './pages/Landing'
import AuthHub from './pages/AuthHub'
import Verify from './pages/Verify'
import UserHome from './pages/user/UserHome'
import NewQuote from './pages/user/NewQuote'
import MyQuotes from './pages/user/MyQuotes'
import QuoteDetail from './pages/user/QuoteDetail'
import Track from './pages/user/Track'
import Weather from './pages/user/Weather'
import Help from './pages/user/Help'
import Profile from './pages/user/Profile'
import AdminDashboard from './pages/admin/AdminDashboard'
import Requests from './pages/admin/Requests'
import RequestDetail from './pages/admin/RequestDetail'
import Pricing from './pages/admin/Pricing'
import People from './pages/admin/People'
import Agents from './pages/admin/Agents'
import Activity from './pages/admin/Activity'
import ReviewsAdmin from './pages/admin/ReviewsAdmin'
import DatabaseAdmin from './pages/admin/DatabaseAdmin'
import Reviews from './pages/user/Reviews'
import { Spinner } from './ui'

function Guard({ role, children }) {
  const { user, ready } = useAuth(); const loc = useLocation()
  if (!ready) return <Spinner />
  if (!user) return <Navigate to={role === 'admin' ? '/admin/login' : '/login'} state={{ from: loc.pathname }} replace />
  if ((user.role === 'admin') !== (role === 'admin')) return <Navigate to={user.role === 'admin' ? '/admin' : '/app'} replace />
  return children
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<AuthHub focus="user" />} />
      <Route path="/admin/login" element={<AuthHub focus="admin" />} />
      <Route path="/verify" element={<Verify />} />
      <Route path="/app" element={<Guard role="user"><Layout /></Guard>}>
        <Route index element={<UserHome />} /><Route path="new" element={<NewQuote />} /><Route path="quotes" element={<MyQuotes />} /><Route path="quotes/:id" element={<QuoteDetail />} />
        <Route path="track" element={<Track />} /><Route path="weather" element={<Weather />} /><Route path="help" element={<Help />} /><Route path="profile" element={<Profile />} /><Route path="reviews" element={<Reviews />} />
      </Route>
      <Route path="/admin" element={<Guard role="admin"><Layout admin /></Guard>}>
        <Route index element={<AdminDashboard />} /><Route path="requests" element={<Requests />} /><Route path="requests/:id" element={<RequestDetail />} />
        <Route path="pricing" element={<Pricing />} /><Route path="reviews" element={<ReviewsAdmin />} /><Route path="people" element={<People />} /><Route path="agents" element={<Agents />} /><Route path="activity" element={<Activity />} /><Route path="database" element={<DatabaseAdmin />} /><Route path="profile" element={<Profile />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
