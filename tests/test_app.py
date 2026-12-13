"""Automated test suite for the Restaurant Management System (PY-HR-001)."""

from datetime import date, time
import pytest

from config import TestConfig
from app import create_app, bcrypt
from app.models import (
    db, User, Table, MenuCategory, MenuItem, Customer,
    Booking, Order, OrderItem, Invoice, RestaurantSetting,
)


@pytest.fixture
def app():
    app = create_app(TestConfig)
    with app.app_context():
        db.create_all()
        hashed = bcrypt.generate_password_hash('admin123').decode('utf-8')
        admin = User(username='admin', email='admin@test.com', password=hashed, role='admin')
        staff_pw = bcrypt.generate_password_hash('staff123').decode('utf-8')
        staff = User(username='staff', email='staff@test.com', password=staff_pw, role='staff')
        cat = MenuCategory(name='Main Course', description='Hearty mains')
        t1 = Table(table_number='T1', capacity=4, status='available', location='Main Hall')
        c1 = Customer(first_name='Aarav', last_name='Sharma', phone='9876543210', email='aarav@test.com')
        setting = RestaurantSetting(key='tax_rate', value='5.0')
        db.session.add_all([admin, staff, cat, t1, c1, setting])
        db.session.flush()

        item = MenuItem(name='Butter Chicken', description='Creamy tomato curry',
                        price=400.0, category_id=cat.id, is_available=True)
        db.session.add(item)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, username, password):
    return client.post('/auth/login', data={'username': username, 'password': password}, follow_redirects=True)


def test_public_pages(client):
    assert client.get('/').status_code == 200
    assert client.get('/menu').status_code == 200
    assert client.get('/bookings/new').status_code == 200


def test_auth_flow(client):
    # Dashboard requires login
    resp = client.get('/dashboard')
    assert resp.status_code == 302

    # Valid login
    resp = login(client, 'admin', 'admin123')
    assert resp.status_code == 200
    assert b'Operations Dashboard' in resp.data

    # Logout
    resp = client.get('/auth/logout', follow_redirects=True)
    assert resp.status_code == 200


def test_menu_crud_and_role_protection(client, app):
    # Staff cannot create menu items
    login(client, 'staff', 'staff123')
    assert client.get('/menu/new').status_code == 403
    client.get('/auth/logout')

    # Admin can create a menu item
    login(client, 'admin', 'admin123')
    with app.app_context():
        cat_id = MenuCategory.query.first().id
    resp = client.post('/menu/new', data={
        'name': 'Paneer Tikka',
        'price': '280',
        'category_id': cat_id,
        'description': 'Grilled cottage cheese',
        'preparation_time': '15',
        'is_available': 'on',
        'is_vegetarian': 'on',
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert b'Paneer Tikka' in resp.data


def test_booking_creation_and_conflict(client, app):
    login(client, 'admin', 'admin123')
    with app.app_context():
        tid = Table.query.first().id
        cid = Customer.query.first().id

    bdate = date.today().isoformat()
    resp = client.post('/bookings/new', data={
        'customer_id': cid,
        'table_id': tid,
        'booking_date': bdate,
        'booking_time': '19:30',
        'number_of_guests': '2',
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert b'booked for' in resp.data

    # Conflicting booking within 1 hour should be rejected
    resp2 = client.post('/bookings/new', data={
        'customer_id': cid,
        'table_id': tid,
        'booking_date': bdate,
        'booking_time': '20:00',
        'number_of_guests': '2',
    }, follow_redirects=True)
    assert b'already booked near that time' in resp2.data


def test_order_kitchen_billing_and_exports(client, app):
    login(client, 'admin', 'admin123')
    with app.app_context():
        tid = Table.query.first().id
        cid = Customer.query.first().id
        mid = MenuItem.query.first().id

    # Create order
    resp = client.post('/orders/new', data={
        'table_id': tid,
        'customer_id': cid,
        'notes': 'Less spicy',
        'item_id[]': [str(mid)],
        'quantity[]': ['2'],
        'instructions[]': [''],
    }, follow_redirects=True)
    assert resp.status_code == 200
    assert b'800.00' in resp.data

    with app.app_context():
        order_id = Order.query.first().id

    # Kitchen display shows the order
    assert b'Butter Chicken' in client.get('/kitchen').data

    # Generate invoice (subtotal 800 + 5% tax = 840)
    resp = client.post(f'/billing/generate/{order_id}', data={'discount_amount': '0'}, follow_redirects=True)
    assert resp.status_code == 200
    assert b'840.00' in resp.data

    with app.app_context():
        inv_id = Invoice.query.first().id

    # Pay invoice
    resp = client.post(f'/billing/invoice/{inv_id}/pay', data={'payment_method': 'upi'}, follow_redirects=True)
    assert b'PAID' in resp.data or b'paid' in resp.data

    # PDF invoice & Excel/PDF reports & API JSON
    assert client.get(f'/billing/invoice/{inv_id}/pdf').status_code == 200
    assert client.get('/billing/reports').status_code == 200
    assert client.get('/billing/reports/export/excel').status_code == 200
    assert client.get('/billing/reports/export/pdf').status_code == 200

    api_resp = client.get('/api/analytics/sales')
    assert api_resp.status_code == 200
    payload = api_resp.get_json()
    assert 'labels' in payload and 'revenue' in payload and 'top_items' in payload
