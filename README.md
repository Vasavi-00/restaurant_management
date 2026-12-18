# Zestora — Multi-Restaurant Food Delivery & Management Platform

A full-stack, 4-portal food discovery, online ordering, kitchen management, and delivery platform built with **React + Vite**, **Django REST Framework + Simple JWT**, and **PostgreSQL**.

---

## Four Connected Portals

1. **Customer Portal (`/`, `/restaurants`, `/menu`, `/cart`, `/checkout`, `/orders`, `/customer`)**
   - Browse approved & active restaurants filtered by delivery location, cuisine, rating, delivery time, and price.
   - Explore restaurant menus organized by category with dietary indicators, dish detail modals, and single-restaurant cart conflict detection.
   - Apply coupon codes, validate delivery addresses against restaurant city, place Cash on Delivery or Razorpay-verified orders, track 8-stage order progress, cancel eligible orders, submit verified ratings/reviews, manage favorites, and view payment history & notifications.
2. **Restaurant Partner Portal (`/partner`)**
   - Register and manage your assigned restaurant's profile, operating hours, logo, and cover image.
   - Manage your restaurant's menu (manual CRUD + **AI Menu Assistant** to generate or parse menus from natural-language prompts with automatic dish thumbnails).
   - Accept or reject incoming orders, update preparation stages, view Pickup OTPs, and track gross sales, platform commission, and net payout.
3. **Delivery Partner Portal (`/delivery`, `/delivery/login`)**
   - Self-register with personal, KYC ID, driving license, vehicle, and bank details (starts `PENDING` until Platform Admin approval).
   - Go Online / Offline safely, accept/reject assignments, execute the 5-stage active delivery flow (Navigate to Restaurant -> Confirm Arrival -> Pickup OTP -> Navigate to Customer -> Delivery OTP), share genuine browser GPS during active deliveries, track daily/weekly/monthly earnings, and raise support tickets.
4. **Platform Admin Portal (`/admin`)**
   - Approve/suspend partner restaurants, assign restaurant owners, set per-restaurant commission %, and manage global food categories & dishes.
   - Review Delivery Partner KYC documents (Approve, Request Additional Docs, Reject, Suspend) and auto-dispatch or manually assign verified online partners.
   - Manage coupons/offers, monitor orders & payments, and inspect marketplace sales & commission analytics.

---

## Local Development Setup

### Prerequisites
- Python 3.12+
- Node.js 18+
- PostgreSQL 15+ (`restaurant_db` database & `restaurant_user` role)

### 1. Backend Setup (`backend/`)
1. Configure environment variables by copying `backend/.env.example` to `backend/.env` and updating your local database password and secret key.
2. Activate your Python virtual environment and install dependencies:
   ```powershell
   cd backend
   .\venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Run PostgreSQL migrations and create a superuser:
   ```powershell
   .\venv\Scripts\python.exe manage.py migrate
   .\venv\Scripts\python.exe manage.py createsuperuser
   ```
4. *(Optional)* Seed sample restaurants, categories/menus, and coupons:
   ```powershell
   .\venv\Scripts\python.exe manage.py seed_sample_restaurants
   .\venv\Scripts\python.exe manage.py seed_sample_menu
   .\venv\Scripts\python.exe manage.py seed_sample_coupons
   ```
5. Start the Django API server:
   ```powershell
   .\venv\Scripts\python.exe manage.py runserver
   ```
   - Admin panel: `http://127.0.0.1:8000/admin/`
   - Live OpenAPI JSON: `http://127.0.0.1:8000/api/schema/`
   - Interactive Swagger UI: `http://127.0.0.1:8000/api/docs/`

### 2. Frontend Setup (`frontend/`)
1. Copy `frontend/.env.example` to `frontend/.env` if customizing `VITE_API_BASE_URL` (defaults to `http://127.0.0.1:8000/api`).
2. Install packages and run Vite dev server:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
3. Open `http://localhost:5173`.

---

## Documentation Index
- [API Reference](docs/API_REFERENCE.md)
- [Database Models](docs/DATABASE_MODELS.md)
- [Deployment & Backup Guide](docs/DEPLOYMENT_GUIDE.md)
- [Project Progress Log](PROJECT_PROGRESS.md)
