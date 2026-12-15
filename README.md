# 🍽️ Restaurant Management System (PY-HR-001)

A complete, full-stack **Restaurant Management System** built with **Flask**, **SQLAlchemy**, **MySQL 8.x**, **Bootstrap 5**, **Chart.js**, **ReportLab (PDF)**, and **OpenPyXL (Excel)**.

- **Task ID:** `PY-HR-001`
- **Student Code:** `DAS-HR-001`
- **Domain:** Hospitality / Restaurant
- **Live Website:** https://restaurant-management-system-4998.onrender.com
- **YouTube Demo:** https://youtu.be/PHZu0TXPlpY
- **Task Link:** https://www.freeinternships.in/blog/

---

## ✨ Features

- **Authentication & Role-Based Access** — Login/Register/Logout with Bcrypt password hashing and `admin`, `manager`, `staff` roles.
- **Public Home & Menu Browsing** — Hero landing page, searchable/filterable menu with Vegetarian, Vegan, and Gluten-Free tags.
- **Menu & Category Management** — Full CRUD for dishes and categories, availability toggles, and prep times (Manager/Admin).
- **Table Management** — Visual floor status grid (`Available`, `Booked`, `Occupied`, `Reserved`) with capacity and zone tracking.
- **Table Booking System** — Public & staff booking form with capacity checks and ±1-hour conflict prevention.
- **Customer Management** — Guest profiles, search, booking history, order history, and lifetime spend.
- **Order Processing** — Interactive order builder, live subtotal calculation, table assignment, and status workflow.
- **Kitchen Display System (KDS)** — Three-column live kitchen board (`Queued`, `Preparing`, `Ready`) with auto-refresh.
- **Billing & Invoicing** — Automatic tax/discount calculation, payment recording (`Cash`, `Card`, `UPI`, `Online`), printable invoices, and PDF download.
- **Reports & Analytics** — Chart.js revenue trend, top-selling dishes doughnut chart, category breakdown, and one-click **PDF** & **Excel (.xlsx)** exports.
- **Settings** — Editable restaurant name, address, phone, opening hours, GST number, currency symbol, and tax rate.

---

## 🛠️ Tech Stack

- **Backend:** Python 3.8+, Flask 3.x, Flask-SQLAlchemy, Flask-Login, Flask-Bcrypt, Flask-WTF
- **Database:** MySQL 8.x (`PyMySQL`) — with automatic local SQLite fallback for instant zero-config testing
- **Frontend:** HTML5, CSS3, Bootstrap 5.3, Bootstrap Icons, Chart.js 4.4
- **Reports:** ReportLab (PDF), OpenPyXL (Excel)
- **Testing:** Pytest

---

## 📁 Project Structure

```text
Restaurant System/
├── app/
│   ├── __init__.py          # Flask app factory, extensions & error handlers
│   ├── models.py            # SQLAlchemy schema (10 models)
│   ├── auth.py              # Login, register, logout blueprint
│   ├── routes.py            # Core routes (dashboard, menu, tables, bookings, customers, orders, KDS, settings)
│   ├── billing.py           # Billing, invoices, PDF & Excel report exports
│   ├── utils.py             # Role decorators, order/invoice generators, settings helpers
│   ├── static/              # Custom CSS & JavaScript
│   └── templates/           # Responsive Bootstrap 5 Jinja2 templates
├── tests/
│   └── test_app.py          # Automated pytest suite
├── config.py                # MySQL + SQLite configuration
├── run.py                   # Entry point
├── seed.py                  # Idempotent sample data seeder (36 menu items, 12 tables, etc.)
├── database.sql             # MySQL 8.x schema + default settings dump
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🚀 Quick Start

### 1. Activate Virtual Environment & Install Dependencies

```powershell
cd "Restaurant System"
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure MySQL 8.x (Recommended)

Import `database.sql` using MySQL Workbench or CLI:

```sql
CREATE DATABASE restaurant_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER 'restaurant_user'@'localhost' IDENTIFIED BY 'your_password';
GRANT ALL PRIVILEGES ON restaurant_db.* TO 'restaurant_user'@'localhost';
FLUSH PRIVILEGES;
```

Copy `.env.example` to `.env` and uncomment `DATABASE_URL`:

```env
DATABASE_URL=mysql+pymysql://restaurant_user:your_password@localhost:3306/restaurant_db?charset=utf8mb4
SECRET_KEY=replace-with-a-strong-random-string
```

*(If you skip `.env`, the app runs immediately using a local SQLite database at `instance/restaurant.db`.)*

### 3. Seed Sample Data

```powershell
python seed.py
```

This creates:
- **Demo Users:**
  - Admin: `admin` / `admin123`
  - Manager: `manager` / `manager123`
  - Staff: `staff` / `staff123`
- **12 Tables**, **6 Menu Categories**, **36 Menu Items**
- **8 Customers**, **6 Bookings**, **9 Orders**, and **6 Paid Invoices** across the last 7 days

### 4. Run the Application

```powershell
python run.py
```

Open **http://localhost:5000** in your browser.

---

## 🧪 Running Tests

```powershell
pytest -v
```

---

## 📸 Screenshots

| Home | Menu |
| :---: | :---: |
| ![Home](screenshots/01_home_desktop.png) | ![Menu](screenshots/02_menu_desktop.png) |

| Dashboard | Table Floor Grid |
| :---: | :---: |
| ![Dashboard](screenshots/05_dashboard.png) | ![Tables](screenshots/06_tables.png) |

| Kitchen Display (KDS) | Billing & Invoices |
| :---: | :---: |
| ![Kitchen Display](screenshots/09_kitchen_display.png) | ![Billing](screenshots/10_billing.png) |

| Reports & Analytics | Mobile View |
| :---: | :---: |
| ![Reports](screenshots/11_reports.png) | ![Mobile Home](screenshots/12_home_mobile.png) |

*(All 13 desktop & mobile screenshots are available in the [`screenshots/`](screenshots/) folder.)*

---

## 📤 Internship Submission Link

Submit and view task details at: https://www.freeinternships.in/blog/
