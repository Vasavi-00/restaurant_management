# Zestora — REST API Reference

Live interactive documentation is served by Django at:
- **OpenAPI 3.0.3 JSON Schema:** `GET /api/schema/`
- **Swagger UI:** `GET /api/docs/`

All protected endpoints expect `Authorization: Bearer <access_token>`.

---

## 1. Accounts & Authentication (`/api/accounts/`)
- `POST /api/accounts/register/` — Customer self-registration (`role = CUSTOMER` enforced)
- `POST /api/accounts/register/partner/` — Restaurant Partner self-registration (`role = RESTAURANT`)
- `POST /api/accounts/register/delivery/` — Delivery Partner KYC registration (`multipart/form-data`, starts `PENDING`)
- `POST /api/accounts/login/` — Username or email login returning `access`, `refresh`, and `user`
- `POST /api/accounts/logout/` — Blacklists the provided `refresh` token
- `POST /api/accounts/token/refresh/` — Rotates refresh token and issues new access token
- `GET, PATCH /api/accounts/profile/` — Current user profile
- `POST /api/accounts/change-password/` — Authenticated password update
- `POST /api/accounts/password-reset/` & `POST /api/accounts/password-reset/confirm/` — Email reset flow
- `GET, POST /api/accounts/users/` & `GET, PATCH /api/accounts/users/<id>/` — Platform Admin user management

## 2. Restaurants & Addresses (`/api/restaurants/`, `/api/addresses/`)
- `GET /api/restaurants/` — Public paginated list of active, approved restaurants (supports `search`, `city`, `area`, `cuisine`, `is_open`, `min_rating`, `max_delivery_time`, `max_cost_for_two`, `ordering`)
- `GET /api/restaurants/locations/` — Active service cities, areas, and cuisines
- `GET /api/restaurants/<slug>/` — Public restaurant detail
- `GET, POST, PATCH /api/restaurants/partner/my-restaurant/` — Partner's single assigned restaurant
- `GET, POST /api/restaurants/admin/manage/` & `/<id>/` — Platform Admin restaurant CRUD, approval & commission %
- `GET, POST /api/addresses/`, `/<id>/`, `POST /<id>/set-default/` — Customer saved addresses

## 3. Menu & Products (`/api/menu/`, `/api/products/`)
- `GET /api/menu/categories/` — Public active categories with dish counts
- `GET, POST /api/menu/admin/categories/` & `/<id>/` — Platform Admin category CRUD
- `GET /api/products/` & `GET /api/products/<id>/` — Public available products (search, category, restaurant, city, dietary_type, price range, bestseller)
- `GET, POST /api/products/partner/my-products/` & `/<id>/` — Strict owner-scoped Partner product CRUD
- `POST /api/products/partner/ai-menu-agent/` & `/commit/` — Partner AI Menu Assistant
- `GET, POST /api/products/admin/manage/` & `/<id>/` — Platform Admin product CRUD

## 4. Coupons, Cart, Orders & Payments (`/api/coupons/`, `/api/cart/`, `/api/orders/`, `/api/payments/`)
- `GET /api/coupons/` & `/api/coupons/admin/manage/` — Active offers and Admin coupon CRUD
- `GET /api/cart/`, `POST /api/cart/items/`, `PATCH, DELETE /api/cart/items/<item_id>/`, `POST /api/cart/apply-coupon/`, `POST /api/cart/remove-coupon/`, `DELETE /api/cart/clear/`
- `POST /api/orders/checkout/` — Atomic order creation from server-calculated cart (`idempotency_key` supported)
- `GET /api/orders/`, `GET /api/orders/<order_number>/`, `POST /api/orders/<order_number>/cancel/`
- `GET /api/orders/partner/`, `POST /api/orders/partner/<order_number>/status/`
- `GET /api/orders/admin/all/`, `POST /api/orders/admin/<order_number>/assign-delivery/`
- `GET /api/payments/config/`, `GET /api/payments/history/`, `POST /api/payments/razorpay/create-order/`, `POST /api/payments/razorpay/verify/`

## 5. Delivery Partner Portal (`/api/delivery/`)
- `GET /api/delivery/dashboard/`, `GET, PATCH /api/delivery/profile/`, `POST /api/delivery/availability/`
- `GET /api/delivery/assignments/`, `POST /api/delivery/assignments/<id>/respond/`, `POST /api/delivery/assignments/<id>/stage/`, `POST /api/delivery/assignments/<id>/location/`
- `GET /api/delivery/earnings/`, `GET, POST /api/delivery/support/`
- `GET /api/delivery/admin/applications/`, `POST /api/delivery/admin/applications/<user_id>/review/`, `POST /api/delivery/admin/auto-dispatch/<order_number>/`, `POST /api/delivery/admin/settlements/<id>/settle/`

## 6. Reviews, Favorites, Notifications & Reports (`/api/reviews/`, `/api/notifications/`, `/api/reports/`)
- `GET, POST /api/reviews/`, `GET /api/reviews/restaurant/<slug>/`, `GET, POST /api/reviews/favorites/restaurants/`, `GET, POST /api/reviews/favorites/products/`
- `GET /api/notifications/`, `POST /api/notifications/<id>/read/`, `POST /api/notifications/read-all/`
- `GET /api/reports/admin/overview/`, `GET /api/reports/partner/overview/`
