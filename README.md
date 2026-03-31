# 🍽️ FoodoraHub — Kenyan Food Delivery Platform

A full-stack food ordering web application built for Kenya, featuring M-Pesa payment integration, vendor dashboards, and real-time order tracking.

---

## 🚀 Tech Stack

| Layer | Technology |
|-------|------------|
| Frontend | HTML5, CSS3, Vanilla JavaScript |
| Backend | Flask (Python 3.10+) |
| Database | MySQL 8.0+ |
| Auth | Werkzeug password hashing + Flask sessions |
| Payments | M-Pesa (transaction code validation) |
| File Storage | `static/uploads/` (vendor food images) |

---

## 📁 Project Structure

```
foodorahub/
├── app.py                  # Main Flask application
├── requirements.txt        # Python dependencies
├── templates/
│   ├── index.html          # Homepage with hero, featured meals, promotions
│   ├── menu.html           # Full menu with filters and search
│   ├── cart.html           # Cart with M-Pesa / Card checkout
│   ├── order_summary.html  # Order confirmation, tracking, rating
│   ├── vendor.html         # Vendor dashboard (add food, manage orders)
│   ├── admin.html          # Admin panel (vendors, orders, stats)
│   ├── login.html          # Login + registration
│   └── 404.html            # Error page
├── static/
│   ├── css/styles.css      # Full responsive stylesheet
│   ├── js/script.js        # Cart management, filters, interactions
│   ├── uploads/            # Vendor food images (auto-created)
│   └── icon/               # Logos and SVGs
├── database/
│   └── schema.sql          # Complete MySQL schema with seed data
└── README.md
```

---

## ⚙️ Setup Instructions

### 1. Prerequisites

- Python 3.10+
- MySQL 8.0+
- pip

### 2. Clone & Install

```bash
git clone <repository-url>
cd foodorahub

# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate     # Linux/Mac
venv\Scripts\activate        # Windows

# Install dependencies
pip install -r requirements.txt
```

### 3. MySQL Setup

```bash
# Log into MySQL
mysql -u root -p

# Run the schema
SOURCE /path/to/foodorahub/database/schema.sql;
```

Or from command line:
```bash
mysql -u root -p < database/schema.sql
```

### 4. Environment Variables

Create a `.env` file or export these variables:

```bash
export SECRET_KEY="your-super-secret-key-here"
export DB_HOST="localhost"
export DB_USER="root"
export DB_PASSWORD="your-mysql-password"
export DB_NAME="foodorahub"
```

For Windows (PowerShell):
```powershell
$env:SECRET_KEY = "your-super-secret-key-here"
$env:DB_HOST = "localhost"
$env:DB_USER = "root"
$env:DB_PASSWORD = "your-mysql-password"
$env:DB_NAME = "foodorahub"
```

### 5. Run the App

```bash
flask run
# or
python app.py
```

Visit: **http://127.0.0.1:5000**

---

## 🔐 Default Accounts

> ⚠️ The seed data uses a placeholder password hash. **Create your own accounts via the Register tab** for a working login. The demo credentials below are for reference only.

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@foodorahub.co.ke | *(register a new admin manually in DB)* |
| Vendor | mama@foodorahub.co.ke | *(register via Register tab, role=Vendor)* |
| Customer | customer@foodorahub.co.ke | *(register via Register tab)* |

**To create an admin account manually:**
```sql
USE foodorahub;
UPDATE Users SET role='ADMIN' WHERE email='youremail@example.com';
```

---

## 📱 M-Pesa Payment Instructions (for customers)

1. Open M-Pesa on your Safaricom phone
2. Go to **Lipa na M-Pesa → Buy Goods & Services**
3. Enter the **Till Number** shown on the cart page (provided by vendor)
4. Enter the exact amount shown
5. Enter your M-Pesa PIN and confirm
6. You will receive an SMS with a **10-character transaction code** (e.g. `QHX4G8KL2A`)
7. Copy that code and paste it into the cart checkout form
8. Click **Place Order** — your order will be confirmed immediately

**Code format:** 10 alphanumeric characters, uppercase (e.g. `ABC123XYZ9`)

---

## 🛡️ Security Features

- Passwords hashed with `werkzeug.security` (PBKDF2-SHA256)
- CSRF tokens on all POST forms (manual implementation)
- Role-based access control: Customer, Vendor, Admin decorators
- Image upload validation: extension + magic byte MIME check
- Files renamed to UUID4 to prevent path traversal
- Parameterized SQL queries (no raw string formatting)
- M-Pesa code uniqueness check (prevents replay attacks)

---

## 🗺️ API Routes Reference

| Method | Route | Description | Auth |
|--------|-------|-------------|------|
| GET | `/` | Homepage | Public |
| GET | `/menu` | Browse food items | Public |
| GET | `/cart` | View cart | Public |
| POST | `/cart/add` | Add item to cart | Public |
| POST | `/cart/update` | Update cart quantity | Public |
| POST | `/cart/checkout` | Place order + payment | Customer |
| GET | `/order-summary/<id>` | Order confirmation | Customer |
| GET | `/api/order-status/<id>` | Poll order status (JSON) | Customer |
| POST | `/rate` | Submit food rating | Customer |
| GET/POST | `/login` | Login + Register | Public |
| GET | `/logout` | Logout | Auth |
| GET | `/vendor` | Vendor dashboard | Vendor |
| POST | `/vendor/add-food` | Add new food item | Vendor |
| POST | `/vendor/edit-food` | Edit food item | Vendor |
| POST | `/vendor/delete-food` | Delete food item | Vendor |
| POST | `/vendor/update-status` | Ship/deliver order | Vendor |
| GET | `/admin` | Admin dashboard | Admin |
| POST | `/admin/toggle-commission` | Toggle commission status | Admin |
| POST | `/admin/remove-vendor` | Deactivate vendor | Admin |

---

## 🎨 Design System

- **Primary Green:** `#1a7a4a` — Kenyan national colour
- **Accent Gold:** `#f5a623` — warmth and richness
- **Typography:** Playfair Display (headings) + DM Sans (body)
- **Mobile-first** responsive grid layout
- Cart badge updates in real-time via JavaScript

---

## 📝 Database Schema Overview

| Table | Description |
|-------|-------------|
| `Users` | Customers and Admins |
| `Vendors` | Restaurant/kitchen owners |
| `FoodItems` | Menu items with category and price |
| `Orders` | Customer orders linking to vendor |
| `OrderItems` | Line items within each order |
| `Payments` | M-Pesa or Card payment records |
| `Ratings` | Star ratings and reviews per food item |

---

## 🔧 Customisation

- **Add real M-Pesa API:** Integrate Safaricom Daraja API for automated payment confirmation (replace the manual code entry)
- **SMS notifications:** Add Africa's Talking SMS API to notify vendors of new orders
- **Maps/delivery tracking:** Integrate Google Maps API for real-time driver tracking
- **Email receipts:** Add Flask-Mail to send order confirmation emails

---

## 📄 License

MIT License — Free to use and modify for personal and commercial projects.

---

*Built with ❤️ for Kenya 🇰🇪 — FoodoraHub 2024*
