# Zestora — Production Deployment & Backup Guide

## 1. Containerized Single-Link Deployment (Railway)
The repository includes a multi-stage [Dockerfile](file:///c:/Python__/Restaurant_Management/Dockerfile), [.dockerignore](file:///c:/Python__/Restaurant_Management/.dockerignore), and [railway.toml](file:///c:/Python__/Restaurant_Management/railway.toml) that builds the React + Vite frontend (`VITE_API_BASE_URL=/api`), collects static files with WhiteNoise, runs PostgreSQL migrations, seeds initial sample restaurants, and serves both the API and SPA behind Gunicorn.

### Required Railway Variables
- `DJANGO_DEBUG=False`
- `DJANGO_SECRET_KEY=<64+ char random secret>`
- `DATABASE_URL=${{Postgres.DATABASE_URL}}` (auto-wired from Railway Postgres)
- `RAILWAY_PUBLIC_DOMAIN` (automatically provided by Railway after generating a public domain)

---

## 2. Environment Configuration (Never Commit `.env`)
Set these environment variables on your production host (based on `backend/.env.example`):

- `DJANGO_DEBUG=False`
- `DJANGO_SECRET_KEY=<64+ char cryptographically random secret>`
- `DJANGO_ALLOWED_HOSTS=api.yourdomain.com,yourdomain.com`
- `DB_NAME=restaurant_db`, `DB_USER=<db_user>`, `DB_PASSWORD=<strong_password>`, `DB_HOST=<pg_host>`, `DB_PORT=5432`
- `CORS_ALLOWED_ORIGINS=https://yourdomain.com`
- `CSRF_TRUSTED_ORIGINS=https://yourdomain.com,https://api.yourdomain.com`
- `FRONTEND_URL=https://yourdomain.com`
- `EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend` (plus SMTP host/credentials)
- `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` (required for live Razorpay online payments)
- `GEMINI_API_KEY` or `OPENAI_API_KEY` *(optional, enhances AI Menu Assistant)*

When `DJANGO_DEBUG=False`, [settings.py](file:///c:/Python__/Restaurant_Management/backend/config/settings.py) automatically enforces:
- `SECURE_SSL_REDIRECT = True`
- `SESSION_COOKIE_SECURE = True` & `CSRF_COOKIE_SECURE = True`
- `SECURE_HSTS_SECONDS = 31536000` (with subdomains & preload)
- `SECURE_CONTENT_TYPE_NOSNIFF = True`, `X_FRAME_OPTIONS = "DENY"`

---

## 2. Backend Build & WSGI Server
1. Apply database migrations:
   ```bash
   python manage.py migrate --noinput
   ```
2. Collect Django admin & DRF static assets:
   ```bash
   python manage.py collectstatic --noinput
   ```
3. Run behind Gunicorn (Linux) or Waitress (Windows) behind Nginx / Caddy TLS reverse proxy:
   ```bash
   gunicorn config.wsgi:application --bind 0.0.0.0:8000 --workers 4
   ```
4. Serve `/media/` via Nginx (`alias /path/to/backend/media/;`) or object storage (S3/GCS) in production, since Django's `static()` helper only serves media when `DEBUG=True`.

---

## 3. Frontend Production Build
Set `VITE_API_BASE_URL=https://api.yourdomain.com/api` in `frontend/.env.production`, then build:
```bash
cd frontend
npm ci
npm run build
```
Serve `frontend/dist/` via Nginx, Vercel, Netlify, or Cloudflare Pages with SPA fallback (`try_files $uri /index.html;`).

---

## 4. PostgreSQL Backup & Restore
### Daily Automated Backup (`pg_dump`)
```bash
pg_dump -h localhost -U restaurant_user -Fc restaurant_db > backup_$(date +%F).dump
```
### Restore
```bash
pg_restore -h localhost -U restaurant_user -d restaurant_db --clean --if-exists backup_YYYY-MM-DD.dump
```
Verify restores periodically in a staging environment before relying on backups.
