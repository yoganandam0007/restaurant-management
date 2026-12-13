# Project Report — Restaurant Management System

| Field | Details |
| :--- | :--- |
| **Task ID** | `PY-HR-001` |
| **Student Code** | `DAS-HR-001` |
| **Domain** | Hospitality / Restaurant |
| **Organization** | Data Alcott Systems (`freeinternships.in`) |
| **Tech Stack** | Python 3.8+, Flask, SQLAlchemy, MySQL 8.x, Bootstrap 5, Chart.js, ReportLab, OpenPyXL |
| **Task Link** | https://www.freeinternships.in/blog/ |

---

## 1. Objective

Design and build a complete, full-stack **Restaurant Management System** using Flask and MySQL to digitize day-to-day restaurant operations—from public menu browsing and table reservations to order taking, kitchen coordination, billing, customer tracking, and sales analytics.

---

## 2. Technology Stack

- **Backend:** Python, Flask, Flask-SQLAlchemy, Flask-Login, Flask-Bcrypt, Flask-WTF (CSRF protection)
- **Database:** MySQL 8.x via PyMySQL (with SQLite fallback for rapid local testing)
- **Frontend:** HTML5, CSS3, Bootstrap 5.3, Bootstrap Icons, Vanilla JavaScript, Chart.js 4.4
- **Reporting & Exports:** ReportLab (PDF invoices & sales reports), OpenPyXL (Excel `.xlsx` exports)
- **Testing:** Pytest

---

## 3. Core Features Implemented

1. **Authentication & RBAC:** Secure user registration/login/logout with Bcrypt password hashing and role-based permissions (`admin`, `manager`, `staff`).
2. **Menu & Category Management:** Browse, search, and filter dishes by category and dietary tags (Vegetarian, Vegan, Gluten-Free). Managers/Admins can create, edit, toggle availability, and delete items and categories.
3. **Table Management:** Visual floor grid tracking table numbers, capacities, zones (`Window`, `Main Hall`, `Patio`, `Private Dining`, `Rooftop`), and live status (`Available`, `Booked`, `Occupied`, `Reserved`).
4. **Table Booking System:** Public and staff reservation form with capacity validation and ±1-hour conflict prevention for the same table.
5. **Customer Management:** Guest profiles with phone/email search, booking history, order history, and lifetime spend calculation.
6. **Order Processing:** Interactive order builder with live subtotal calculation, table/customer linkage, kitchen notes, and status progression (`Pending → Confirmed → Preparing → Ready → Served → Completed`).
7. **Kitchen Display System (KDS):** Three-column live kitchen board (`Queued`, `Preparing`, `Ready`) with one-click status transitions and 30-second auto-refresh.
8. **Billing & Invoicing:** Automatic invoice generation with configurable tax rate and discounts, multi-method payment recording (`Cash`, `Card`, `UPI`, `Online`), print-ready layout, and downloadable PDF invoices.
9. **Reports & Analytics:** Interactive Chart.js 7-day/14-day revenue charts, top-selling dishes doughnut chart, category breakdown table, and one-click PDF & Excel exports.
10. **Restaurant Settings:** Admin-editable branding, address, phone, email, opening hours, GSTIN, currency symbol, and tax rate.

---

## 4. Database Design

The relational schema in `app/models.py` and `database.sql` consists of **10 normalized tables**:

- `user` — Staff/manager/admin accounts with hashed passwords and roles
- `table` — Physical dining tables, capacity, zone, and live status
- `menu_category` — Logical menu groupings
- `menu_item` — Dishes with price, prep time, availability, and dietary flags
- `customer` — Guest contact profiles
- `booking` — Table reservations linked to `customer` and `table`
- `order` — Orders linked to `customer`, `table`, and `user` (`created_by`)
- `order_item` — Line items linking `order` and `menu_item` with quantity and unit price snapshot
- `invoice` — One-to-one billing record for an `order` with tax, discount, and payment status
- `restaurant_setting` — Key-value configuration store

---

## 5. Verification & Testing

Automated end-to-end tests in `tests/test_app.py` verify:
- Public routes (`/`, `/menu`, `/bookings/new`)
- Authentication redirect, login, and logout
- Role-based access control (staff blocked from `/menu/new` with `403`, admin allowed)
- Table booking creation and ±1-hour conflict rejection
- Full order → Kitchen Display → Invoice generation (with 5% tax) → Payment → PDF/Excel export → `/api/analytics/sales` JSON API

Result: **5/5 tests passing** (`python -m pytest -v`).

---

## 6. Learning Outcomes

- Designing normalized relational schemas with SQLAlchemy foreign keys, relationships, and cascade rules
- Structuring modular Flask apps using Blueprints and the application factory pattern
- Implementing secure session auth, Bcrypt password hashing, CSRF protection, and RBAC decorators
- Generating dynamic PDFs (ReportLab), Excel workbooks (OpenPyXL), and Chart.js dashboards from aggregated SQL queries
- Writing automated integration tests using Flask's test client and in-memory SQLite
