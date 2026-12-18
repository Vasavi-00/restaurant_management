import { Route, Routes } from 'react-router-dom'
import { CustomerPortalRoute } from './components/CustomerPortalRoute'
import { ProtectedRoute } from './components/ProtectedRoute'
import { PublicOnlyRoute } from './components/PublicOnlyRoute'
import { MainLayout } from './layouts/MainLayout'
import { AdminDashboard } from './pages/AdminDashboard'
import { AdminLoginPage } from './pages/AdminLoginPage'
import { CartPage } from './pages/CartPage'
import { CheckoutPage } from './pages/CheckoutPage'
import { CustomerDashboard } from './pages/CustomerDashboard'
import { DeliveryDashboard } from './pages/DeliveryDashboard'
import { DeliveryLoginPage } from './pages/DeliveryLoginPage'
import { ForgotPasswordPage } from './pages/ForgotPasswordPage'
import { HelpSupportPage } from './pages/HelpSupportPage'
import { HomePage } from './pages/HomePage'
import { LoginPage } from './pages/LoginPage'
import { MenuExplorePage } from './pages/MenuExplorePage'
import { MyOrdersPage } from './pages/MyOrdersPage'
import { NotFoundPage } from './pages/NotFoundPage'
import { OrderTrackingPage } from './pages/OrderTrackingPage'
import { PartnerDashboard } from './pages/PartnerDashboard'
import { ProfilePage } from './pages/ProfilePage'
import { RegisterPage } from './pages/RegisterPage'
import { ResetPasswordPage } from './pages/ResetPasswordPage'
import { RestaurantDetailPage } from './pages/RestaurantDetailPage'
import { RestaurantsPage } from './pages/RestaurantsPage'
import { UnauthorizedPage } from './pages/UnauthorizedPage'
import { ROLES } from './utils/authStorage'

export default function App() {
  return (
    <Routes>
      <Route element={<MainLayout />}>
        <Route element={<CustomerPortalRoute />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/restaurants" element={<RestaurantsPage />} />
          <Route path="/restaurants/:slug" element={<RestaurantDetailPage />} />
          <Route path="/menu" element={<MenuExplorePage />} />
          <Route path="/help" element={<HelpSupportPage />} />
        </Route>

        <Route element={<PublicOnlyRoute />}>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/delivery/login" element={<DeliveryLoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route path="/reset-password" element={<ResetPasswordPage />} />
        </Route>

        <Route element={<ProtectedRoute />}>
          <Route path="/profile" element={<ProfilePage />} />
        </Route>

        <Route element={<ProtectedRoute allowedRoles={[ROLES.CUSTOMER]} />}>
          <Route path="/customer" element={<CustomerDashboard />} />
          <Route path="/cart" element={<CartPage />} />
          <Route path="/checkout" element={<CheckoutPage />} />
          <Route path="/orders" element={<MyOrdersPage />} />
          <Route path="/orders/:orderNumber" element={<OrderTrackingPage />} />
        </Route>

        <Route element={<ProtectedRoute allowedRoles={[ROLES.RESTAURANT]} />}>
          <Route path="/partner" element={<PartnerDashboard />} />
        </Route>

        <Route element={<ProtectedRoute allowedRoles={[ROLES.ADMIN]} />}>
          <Route path="/admin" element={<AdminDashboard />} />
        </Route>

        <Route element={<ProtectedRoute allowedRoles={[ROLES.DELIVERY]} />}>
          <Route path="/delivery" element={<DeliveryDashboard />} />
        </Route>

        <Route path="/admin/login" element={<AdminLoginPage />} />
        <Route path="/unauthorized" element={<UnauthorizedPage />} />
        <Route path="*" element={<NotFoundPage />} />
      </Route>
    </Routes>
  )
}
