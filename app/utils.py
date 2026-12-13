"""Utility helpers and authorization decorators."""

import random
import string
from datetime import datetime
from functools import wraps
from flask import abort, flash, redirect, url_for
from flask_login import current_user

from app.models import RestaurantSetting


def role_required(*roles):
    """Restrict access to authenticated users with one of the specified roles."""
    def decorator(f):
        @wraps(f)
        def wrapped(*args, **kwargs):
            if not current_user.is_authenticated:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('auth.login'))
            if current_user.role not in roles:
                flash('You do not have permission to perform this action.', 'danger')
                abort(403)
            return f(*args, **kwargs)
        return wrapped
    return decorator


def generate_order_number():
    """Generate a unique human-readable order number like ORD-20261213-A1B2."""
    date_part = datetime.now().strftime('%Y%m%d')
    rand_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f'ORD-{date_part}-{rand_part}'


def generate_invoice_number():
    """Generate a unique human-readable invoice number like INV-20261213-X9K3."""
    date_part = datetime.now().strftime('%Y%m%d')
    rand_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f'INV-{date_part}-{rand_part}'


def get_tax_rate():
    """Return configured tax rate as a float percentage (e.g., 5.0 for 5%)."""
    try:
        return float(RestaurantSetting.get_value('tax_rate', '5.0'))
    except (TypeError, ValueError):
        return 5.0


def get_currency_symbol():
    """Return configured currency symbol."""
    return RestaurantSetting.get_value('currency_symbol', '₹')


def get_restaurant_info():
    """Return dictionary of restaurant settings for templates and PDFs."""
    return {
        'name': RestaurantSetting.get_value('restaurant_name', 'Saffron & Spice Bistro'),
        'tagline': RestaurantSetting.get_value('tagline', 'Fresh Flavors, Warm Hospitality'),
        'address': RestaurantSetting.get_value('address', '42 MG Road, Bengaluru, Karnataka 560001'),
        'phone': RestaurantSetting.get_value('phone', '+91 96000 95045'),
        'email': RestaurantSetting.get_value('email', 'contact@saffronbistro.example'),
        'hours': RestaurantSetting.get_value('opening_hours', '11:00 AM – 11:00 PM Daily'),
        'tax_rate': get_tax_rate(),
        'currency': get_currency_symbol(),
        'gst_number': RestaurantSetting.get_value('gst_number', '29ABCDE1234F1Z5'),
    }
