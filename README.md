# FoodDelivery SaaS (Django + PostgreSQL)

A multi-tenant Food Delivery platform (like Foodpanda) built with Python (Django) and PostgreSQL, featuring 30 modules, role-based access control (`customer`, `restaurant`, `rider`, `admin`, `super_admin`), and a single-page AJAX (`fetch`) frontend.

## Why publishing shows the static demo

CodeAIBC's live preview and Publish button only serve **static files** (HTML, CSS, JS). Django server code does not run there. So the published site is the browser demo in `index.html` (root), which uses demo data and `localStorage` — data is saved only in that browser. The full Django backend in this project runs locally as described below.

## Quick Start (Local Development)

1. Activate the virtual environment:
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
2. Run migrations and seed demo data:
   ```powershell
   python manage.py migrate
   python manage.py seed_demo
   ```
3. Start the server:
   ```powershell
   python manage.py runserver
   ```
4. Open `http://127.0.0.1:8000/` and sign in with:
   - **Tenant Admin**: `admin_lb` / `DemoPass123!`
   - **Super Admin**: `superadmin` / `SuperPassword123!`
   - **Restaurant**: `rest_lb` / `DemoPass123!`
   - **Rider**: `rider_lb` / `DemoPass123!`
   - **Customer**: `cust_lb` / `DemoPass123!`

## Running Tests

```powershell
python manage.py test
```

## Production Go-Live Steps (Ubuntu + PostgreSQL + Gunicorn + Nginx + HTTPS)

1. **Environment Variables (`.env`)**:
   Copy `.env.example` to `.env`, set `DEBUG=False`, a strong `SECRET_KEY`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and PostgreSQL credentials (`DB_ENGINE=django.db.backends.postgresql`).
2. **PostgreSQL Setup**:
   ```bash
   sudo -u postgres psql -c "CREATE DATABASE fooddelivery_db;"
   sudo -u postgres psql -c "CREATE USER fooddelivery_user WITH PASSWORD 'strong-db-password';"
   sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE fooddelivery_db TO fooddelivery_user;"
   ```
3. **Collect Static & Migrate**:
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   ```
4. **Gunicorn Service (`/etc/systemd/system/fooddelivery.service`)**:
   ```ini
   [Unit]
   Description=FoodDelivery Gunicorn
   After=network.target

   [Service]
   User=www-data
   WorkingDirectory=/var/www/fooddelivery
   ExecStart=/var/www/fooddelivery/venv/bin/gunicorn config.wsgi:application --bind 127.0.0.1:8000 --workers 3

   [Install]
   WantedBy=multi-user.target
   ```
5. **Nginx + HTTPS (Certbot)**:
   Proxy `https://yourdomain.com` to `http://127.0.0.1:8000`, serve `/static/` and `/media/`, and run `sudo certbot --nginx -d yourdomain.com`.
6. **Daily PostgreSQL Backups (Cron)**:
   ```bash
   0 2 * * * pg_dump -U fooddelivery_user fooddelivery_db | gzip > /var/backups/fooddelivery_$(date +\%F).sql.gz
   ```
