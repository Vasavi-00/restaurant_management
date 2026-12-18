# Zestora — PostgreSQL Database Architecture

All application data is persisted in PostgreSQL (`restaurant_db`) using Django ORM models and versioned migrations.

## Core Models & Relationships

### `accounts`
- **`User`** (`AbstractUser`): `role` (`CUSTOMER`, `RESTAURANT`, `DELIVERY`, `ADMIN`), `phone`.
- **`DeliveryPartnerProfile`** (`OneToOne` -> `User`): KYC fields (`profile_photo`, `date_of_birth`, `residential_address`, `city`, `id_document_type`, `id_document_number`, `id_document`), vehicle/license (`vehicle_type`, `vehicle_number`, `license_number`, `license_document`), bank settlement (`bank_account_holder`, `bank_account_number`, `bank_ifsc_code`, `bank_name`), verification (`verification_status`, `verification_notes`, `is_verified`), `is_online`, and nullable genuine GPS coordinates (`last_latitude`, `last_longitude`, `last_location_at`).

### `restaurants` & `addresses`
- **`Restaurant`**: Multi-restaurant profile, `slug` (unique), `owner` (`FK` -> `User`), `approval_status` (`PENDING`, `APPROVED`, `REJECTED`, `SUSPENDED`), `commission_percentage`, `logo` & `cover_image`, location (`address`, `area`, `city`, `state`, `postal_code`, nullable `latitude`/`longitude`), hours, `is_open`, `is_active`, `is_delivery_available`, `is_featured`, `minimum_order_amount`, `delivery_fee`, `average_cost_for_two`, aggregated `rating` & `total_ratings`.
- **`Address`** (`FK` -> `User`): `label` (`HOME`, `WORK`, `OTHER`), `full_name`, `phone`, `house_number`, `street`, `area`, `city`, `state`, `postal_code`, `delivery_instructions`, nullable `latitude`/`longitude`, `is_default` (atomic single-default constraint per user).

### `menu` & `products`
- **`Category`**: `name` (unique), `slug` (unique), `description`, `image`, `display_order`, `is_active`.
- **`Product`** (`FK` -> `Restaurant`, `FK` -> `Category`): `name`, unique `(restaurant, slug)`, `description`, `ingredients`, `image`, `price`, `discounted_price`, `dietary_type` (`VEG`, `NON_VEG`, `EGGETARIAN`, `VEGAN`), `is_available`, `is_bestseller`, `is_featured`, `preparation_time_minutes`.

### `coupons` & `cart`
- **`Coupon`**: `code` (unique uppercase), `title`, optional `restaurant` (`FK`), `discount_type` (`PERCENTAGE`/`FIXED`), `discount_value`, `max_discount_amount`, `min_order_amount`, `valid_from`, `valid_until`, `usage_limit`, `used_count`, `is_active`.
- **`Cart`** (`OneToOne` -> `User`, `FK` -> `Restaurant`, `FK` -> `Coupon`) & **`CartItem`** (`FK` -> `Cart`, `FK` -> `Product`, `quantity`, unique `(cart, product)`).

### `orders`, `payments` & `delivery`
- **`Order`**: `order_number` (unique), `customer`, `restaurant`, `delivery_partner`, `delivery_address`, `delivery_address_snapshot` (JSON), `subtotal`, `discount_amount`, `tax_amount`, `delivery_fee`, `platform_fee`, `final_total`, `payment_method`, `payment_status`, `status`, `idempotency_key` (unique per customer).
- **`OrderItem`**: Immutable snapshots (`product_name_snapshot`, `dietary_type_snapshot`, `unit_price_snapshot`, `quantity`, `item_subtotal`).
- **`OrderStatusHistory`**: Immutable audit trail (`order`, `status`, `note`, `changed_by`, `created_at`).
- **`PaymentTransaction`**: `order`, `customer`, `payment_method`, `amount`, `status`, `gateway_order_id`, `gateway_payment_id`, `gateway_signature`, `paid_at`.
- **`DeliveryAssignment`** (`FK` -> `Order`, `FK` -> `User`): `status`, `pickup_otp`, `delivery_otp`, `delivery_fee_earning`, `incentive_amount`, `deduction_amount`, `total_earning`, `settlement_status`, stage timestamps (`assigned_at`, `expires_at`, `accepted_at`, `arrived_at`, `picked_up_at`, `delivered_at`).
- **`DeliverySupportTicket`**: `delivery_partner`, optional `assignment`, `category`, `subject`, `description`, `status`, `admin_response`.

### `reviews` & `notifications`
- **`Review`**: `OneToOne` -> `Order` (enforces verified delivered orders and prevents duplicates), `rating` (1–5), `comment`.
- **`FavoriteRestaurant`** & **`FavoriteProduct`**: Unique per user.
- **`Notification`**: `user`, optional `order`, `event_type`, `title`, `message`, `is_read`.
