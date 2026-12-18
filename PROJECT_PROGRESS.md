# Zestora — Project Progress

## Technology Stack
- **Frontend:** React 19, Vite, React Router, Axios, CSS3
- **Backend:** Python 3.12, Django 6.1, Django REST Framework, Simple JWT
- **Database:** PostgreSQL (`restaurant_db` with `restaurant_user`)

---

## Completed Phases

### PHASE 1: Project Inspection & Setup Verification — COMPLETED
- Preserved custom `accounts.User` model (`CUSTOMER`, `ADMIN`, `DELIVERY` roles + `phone`), PostgreSQL configuration (`restaurant_db`), and existing migrations.
- Externalized secrets & config to `backend/.env` (gitignored) and `backend/.env.example`.
- Configured `MEDIA_URL` / `MEDIA_ROOT`, `STATIC_ROOT`, `EMAIL_BACKEND`, and CORS origins.
- Added shared `config/pagination.py` and `config/validators.py` (Pillow-verified image upload validation).

### PHASE 2: Complete Authentication & User Management — COMPLETED
- JWT login (username or email), customer registration, profile retrieval/update, and password change.
- Refresh-token blacklisting (`rest_framework_simplejwt.token_blacklist`) on logout and token rotation.
- Password reset request & confirmation endpoints + React pages (`/forgot-password`, `/reset-password`).
- API rate throttling (`ScopedRateThrottle` on auth endpoints) and role permissions (`IsAdminRole`, `IsDeliveryRole`, `IsCustomerRole`).
- Admin user management (create Delivery/Admin/Customer accounts, filter/search, toggle active status with self-disable guard).
- Verified with 6 automated tests in `backend/accounts/tests.py`.

### PHASE 3: Restaurant, Location & 4-Portal Foundation — COMPLETED
- **4-Role Architecture (`accounts`):**
  - Preserved custom `User` model (`CUSTOMER`, `RESTAURANT`, `DELIVERY`, `ADMIN` roles + `phone`) and added `DeliveryPartnerProfile` (`vehicle_type`, `vehicle_number`, `license_number`, `is_online`, `is_verified`).
  - Added dedicated self-registration endpoints for Customers (`/api/accounts/register/`), Restaurant Partners (`/api/accounts/register/partner/`), and Delivery Partners (`/api/accounts/register/delivery/`), plus `/api/accounts/delivery/profile/` for online/offline & vehicle management.
- **Backend (`restaurants` & `addresses` apps):**
  - `Restaurant` model with multi-restaurant support, `approval_status` (`PENDING`/`APPROVED`/`REJECTED`/`SUSPENDED`), `commission_percentage`, logo & cover image uploads, cuisine types, address, area, city, state, postal code, nullable `latitude`/`longitude` for future geocoding, hours, open/active/delivery/featured flags, delivery ETA, min order, delivery fee, cost for two, and DB indexes.
  - Public discovery endpoints (`/api/restaurants/`, `/api/restaurants/locations/`, `/api/restaurants/<slug>/`) showing only active & approved restaurants, with search, city/area/cuisine/rating/cost/open filtering and sorting.
  - Restaurant Partner endpoints (`/api/restaurants/partner/my-restaurants/`, `/api/restaurants/partner/my-restaurants/<pk>/`) for registering & managing own restaurants.
  - Platform Admin endpoints (`/api/restaurants/admin/manage/`, `/api/restaurants/admin/manage/<pk>/`) for approving/suspending restaurants, setting commission %, and managing customers, delivery verification, and all users.
  - Customer `Address` model & CRUD + `/set-default/` API (`/api/addresses/`) with atomic default switching and strict ownership checks.
  - PostgreSQL migrations generated and applied (`accounts.0002_alter_user_role_deliverypartnerprofile`, `restaurants.0001_initial`, `restaurants.0002_restaurant_approval_status_and_more`, `addresses.0001_initial`).
- **Frontend (4 Dedicated Portals):**
  - Original **Zestora** brand identity (warm orange/light palette, SVG emblem, responsive navbar & footer).
  - Multi-portal registration (`/register?role=customer|partner|delivery`) and role-based routing to:
    1. **Customer Portal (`/customer`)** — Saved addresses, location selector, restaurant browsing.
    2. **Restaurant Partner Portal (`/partner`)** — Register restaurant, edit details/images, toggle Open/Closed, view approval & commission %.
    3. **Delivery Partner Portal (`/delivery`)** — Go Online/Offline toggle, vehicle & license profile, verification status.
    4. **Platform Admin Portal (`/admin`)** — Approve/suspend restaurants, set commissions, verify delivery partners, manage customers & staff.

### PHASE 4: Food Categories, Product Management & Partner Isolation — COMPLETED
- **Backend (`menu` & `products` apps + strict Partner isolation):**
  - Added `IsRestaurantOwner` object-level permission in `accounts/permissions.py` enforcing that Restaurant Partners can only access/modify their own assigned restaurant and its products (`403 Forbidden` on cross-restaurant access).
  - Added `/api/restaurants/partner/my-restaurant/` (`GET, POST, PATCH`) so each Restaurant Partner loads and manages only their assigned restaurant.
  - Updated `PartnerProductSerializer` & `PartnerProductDetailView` so new dishes automatically bind to the logged-in partner's assigned restaurant and cross-restaurant access/mutations return `403 Forbidden`.
  - Enforced `is_available=True` on public customer menu endpoints (`/api/products/`) so customers selecting a restaurant see only its available items.
  - Added Restaurant A vs Restaurant B cross-tenant isolation tests in `restaurants/tests.py` and `products/tests.py`.
- **Frontend:**
  - Separated Customer Website routes (`/`, `/restaurants`, `/restaurants/:slug`, `/menu`) via `CustomerPortalRoute` and role-specific navigation in `MainLayout` so logged-in Restaurant Partners and Delivery Partners operate exclusively inside their dedicated portals without seeing customer discovery feeds.
  - Rebuilt `PartnerDashboard` (`/partner`) around the logged-in owner's single assigned restaurant (Menu Management tab + Restaurant Profile tab) and removed restaurant selection/filter dropdowns from `ProductManagerPanel` in partner mode.
  - Added **AI Menu Assistant** (`backend/products/ai_menu_agent.py` + `/api/products/partner/ai-menu-agent/` + `AiMenuAgentPanel.jsx`) allowing Restaurant Partners to generate or parse full restaurant menus from natural-language prompts with preview editing, automatic dish image generation, and one-click PostgreSQL saving.
  - Fixed dish image rendering in `ProductManagerPanel` (added 52x52 thumbnails + live upload preview + `resolveMediaUrl` + Vite `/media` proxy).
  - Added owner assignment dropdown in `AdminDashboard` (`/admin`) so Platform Admins can assign Restaurant Partner accounts to restaurants.

### PHASE 5–13: Complete Customer Portal & End-to-End Ordering Lifecycle — COMPLETED
- **Backend (`coupons`, `cart`, `orders`, `payments`, `reviews`, `notifications` apps):**
  - `Coupon` model & API (`/api/coupons/`, admin CRUD) with minimum order, validity window, usage limits, restaurant-specific or platform-wide discounts (`WELCOME50`, `ZESTORA75`, `FEAST20` seeded).
  - Single-restaurant `Cart` & `CartItem` APIs (`/api/cart/`) with `409 DIFFERENT_RESTAURANT` conflict detection, coupon validation, and server-side calculation of subtotal, discount, GST, delivery fee, and platform fee.
  - `Order`, `OrderItem` (price & name snapshots), `OrderStatusHistory` (audit trail), delivery-city validation, idempotency keys, cancellation policy (`PENDING`/`CONFIRMED`), and RBAC-enforced status transitions across Customer, Restaurant Partner, Delivery Partner, and Platform Admin (`/api/orders/`).
  - `PaymentTransaction` (`/api/payments/`) supporting Cash on Delivery and server-verified Razorpay HMAC-SHA256 signature verification (`/api/payments/razorpay/create-order/`, `/verify/`), plus refund status updates on cancellation/rejection.
  - `Review`, `FavoriteRestaurant`, `FavoriteProduct` (`/api/reviews/`) allowing verified ratings only on `DELIVERED` orders (with automatic restaurant rating recalculation) and saved favorites.
  - `Notification` (`/api/notifications/`) generating persistent in-app alerts for registration, order placement, acceptance/rejection, preparation, delivery assignment, pickup, out-for-delivery, delivery, and cancellation.
- **Frontend:**
  - `CartContext` & `CartConflictModal`, interactive `+ Add` / quantity steppers on `ProductCard` and `ProductDetailModal`.
  - Complete Customer Portal pages: `CartPage` (`/cart`), `CheckoutPage` (`/checkout`), `MyOrdersPage` (`/orders`), `OrderTrackingPage` (`/orders/:orderNumber` with 8-step timeline, live polling, cancellation, and rating form), `CustomerDashboard` (`/customer` with Overview/Addresses, Orders, Favorites, Payments, Notifications), and `HelpSupportPage` (`/help`).
  - Enhanced `HomePage` (Special Offers, Food Categories, Near You, Top-Rated Restaurants, Recommended Dishes) and `RestaurantDetailPage` (Favorite toggle, Customer Reviews, View Cart bar).
  - Wired order & delivery controls inside `PartnerDashboard` (Incoming Orders tab), `DeliveryDashboard` (Assigned Deliveries actions), and `AdminDashboard` (Orders + Delivery Assignment + Payments tabs).

### PHASE 10 (Extended): Complete Delivery Partner Portal & KYC Verification — COMPLETED
- **Backend (`accounts` & `delivery` apps):**
  - Extended `DeliveryPartnerProfile` (`accounts.0003`) with profile photo, DOB, residential address, city, vehicle/license numbers & uploaded docs, ID document type/number/file, bank account settlement details, `verification_status` (`PENDING`, `APPROVED`, `REJECTED`, `DOCS_REQUESTED`, `SUSPENDED`), `verification_notes`, and nullable genuine GPS coordinates.
  - Created `delivery` app (`DeliveryAssignment`, `DeliverySupportTicket`) with assignment acceptance/rejection/expiry, 5-stage active delivery flow (`ARRIVED_AT_RESTAURANT` -> `PICKED_UP` with restaurant `pickup_otp` -> `OUT_FOR_DELIVERY` -> `DELIVERED` with customer `delivery_otp` -> `FAILED`), genuine active-delivery GPS sharing, backend-calculated earnings (`today`/`weekly`/`monthly`, `PENDING` vs `SETTLED`), and support tickets (`/api/delivery/`).
  - Added Platform Admin KYC document review (`/api/delivery/admin/applications/`, `/review/`), auto-dispatch (`/api/delivery/admin/auto-dispatch/<order_number>/`), and payout settlement (`/api/delivery/admin/settlements/<pk>/settle/`).
  - Synchronized `pickup_otp` to Restaurant Partner orders and `delivery_otp` + shared GPS coordinates to Customer `OrderTrackingPage`.
- **Frontend:**
  - Dedicated Delivery Partner sign-in (`/delivery/login`), full KYC/vehicle/bank registration (`/register?role=delivery`), verification-gated onboarding screen, and 6-tab **Delivery Partner Portal** (`/delivery`: Dashboard & 5-Stage Active Task, Earnings, Filterable History, KYC & Bank Profile with re-verification guard, Support Tickets, Notifications).
  - Upgraded Platform Admin **Delivery** tab with document viewer links, Approve/Request Docs/Reject/Suspend controls, and Auto-Assign dispatch on **Orders**.

### PHASE 14: Analytics Reports, Coupons UI, OpenAPI Docs, Security & Deployment Prep — COMPLETED
- **Backend (`reports` & `config`):**
  - Added `reports` app (`/api/reports/admin/overview/` and `/api/reports/partner/overview/`) computing live PostgreSQL order counts, gross/today sales, platform commission, net partner payouts, 7-day sales trends, and best-selling items with strict role & restaurant isolation.
  - Added live OpenAPI 3.0.3 schema (`/api/schema/`) and Swagger UI (`/api/docs/`) in `backend/config/openapi.py`.
  - Hardened `backend/config/settings.py` & `backend/.env.example` with `CSRF_TRUSTED_ORIGINS`, `SECURE_CONTENT_TYPE_NOSNIFF`, `X_FRAME_OPTIONS = "DENY"`, `SECURE_REFERRER_POLICY`, conditional `if not DEBUG:` HTTPS/HSTS/cookie settings, and structured `LOGGING`.
- **Frontend:**
  - Added Admin **Coupons** management (`CouponManagerPanel.jsx`) and **Reports** analytics tab in `AdminDashboard.jsx`.
  - Added Restaurant Partner **Sales & Reports** tab in `PartnerDashboard.jsx` and responsive trend bar styling in `App.css`.
- **Documentation:**
  - Created `README.md`, `docs/API_REFERENCE.md`, `docs/DATABASE_MODELS.md`, and `docs/DEPLOYMENT_GUIDE.md`.

---

## Status
All 14 Phases + Complete Admin Portal Operations Suite Complete.

### Admin Portal Upgrade (`platform_ops` & Admin Portal Control Center) — COMPLETED
- **Backend (`platform_ops`, `accounts`, `restaurants`, `orders`, `payments`, `reviews`, `notifications`, `reports`, `delivery`):**
  - Added `PlatformSettings`, `PlatformSettingHistory`, `AuditLog`, `SupportTicket`, `CommissionHistory`, `RestaurantSettlement`, and `SettlementOrder` (`platform_ops.0001`).
  - Added restaurant KYC/moderation fields (`DOCS_REQUESTED`, `fssai_license_number`, `gst_number`, `verification_document`, `verification_notes`, `rejection_reason`), immutable order commission snapshots (`commission_rate_snapshot`, `commission_amount`, `restaurant_earning`), `admin_level` & `suspension_reason` on `User`, and review reporting/hiding moderation fields.
  - Wired dedicated Admin APIs for restaurant KYC moderation/insights, customer detail inspection, audited order override & multi-filtering, commission rules & non-duplicative settlement payouts, payment filtering & Razorpay/COD refund guard, centralized cross-portal support tickets, review moderation with automatic average-rating recalculation, broadcast announcements, platform settings + history, and CSV exports (`orders`, `restaurants`, `delivery`, `payments`, `coupons`).
- **Frontend:**
  - Created dedicated `/admin/login` (`AdminLoginPage.jsx`) rejecting non-admin roles with immediate session cleanup.
  - Expanded `/admin` (`AdminDashboard.jsx`, `AdminOverviewPanel.jsx`, `AdminFinancePanels.jsx`, `AdminGovernancePanels.jsx`) into a complete 16-tab Platform Control Center and wired `SupportTicketPanel.jsx` into Customer Help (`/help`) and Partner Support tabs.
