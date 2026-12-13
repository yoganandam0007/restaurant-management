"""Main application routes: home, dashboard, menu, tables, bookings, customers, orders, kitchen, settings."""

from datetime import datetime, date, time, timedelta
from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from sqlalchemy import func, or_

from app.models import (
    db, Table, MenuCategory, MenuItem, Customer,
    Booking, Order, OrderItem, Invoice, RestaurantSetting, utcnow,
)
from app.utils import generate_order_number, role_required

main_bp = Blueprint('main', __name__)


# ---------------------------------------------------------------------------
# Public Home & Dashboard
# ---------------------------------------------------------------------------

@main_bp.route('/')
def index():
    categories = MenuCategory.query.order_by(MenuCategory.name).all()
    featured_items = MenuItem.query.filter_by(is_available=True).limit(8).all()
    stats = {
        'dishes': MenuItem.query.filter_by(is_available=True).count(),
        'tables': Table.query.count(),
        'categories': len(categories),
    }
    return render_template('index.html', categories=categories, featured_items=featured_items, stats=stats)


@main_bp.route('/dashboard')
@login_required
def dashboard():
    today = date.today()
    today_start = datetime.combine(today, time.min)
    today_end = datetime.combine(today, time.max)

    today_orders = Order.query.filter(Order.created_at.between(today_start, today_end)).count()
    today_revenue = db.session.query(func.coalesce(func.sum(Invoice.final_amount), 0.0)).filter(
        Invoice.payment_status == 'paid',
        Invoice.paid_at.between(today_start, today_end),
    ).scalar() or 0.0
    total_revenue = db.session.query(func.coalesce(func.sum(Invoice.final_amount), 0.0)).filter(
        Invoice.payment_status == 'paid',
    ).scalar() or 0.0
    today_bookings = Booking.query.filter(
        Booking.booking_date == today,
        Booking.status.in_(['pending', 'confirmed']),
    ).count()
    active_orders_count = Order.query.filter(
        Order.status.in_(['pending', 'confirmed', 'preparing', 'ready'])
    ).count()
    available_tables = Table.query.filter_by(status='available').count()
    total_tables = Table.query.count()
    total_customers = Customer.query.count()

    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(6).all()
    upcoming_bookings = Booking.query.filter(
        Booking.booking_date >= today,
        Booking.status.in_(['pending', 'confirmed']),
    ).order_by(Booking.booking_date, Booking.booking_time).limit(5).all()

    return render_template(
        'dashboard.html',
        kpis={
            'today_orders': today_orders,
            'today_revenue': round(float(today_revenue), 2),
            'total_revenue': round(float(total_revenue), 2),
            'today_bookings': today_bookings,
            'active_orders': active_orders_count,
            'available_tables': available_tables,
            'total_tables': total_tables,
            'total_customers': total_customers,
        },
        recent_orders=recent_orders,
        upcoming_bookings=upcoming_bookings,
    )


# ---------------------------------------------------------------------------
# Menu Management
# ---------------------------------------------------------------------------

@main_bp.route('/menu')
def menu_list():
    category_id = request.args.get('category', type=int)
    diet = request.args.get('diet', '').strip()
    search = request.args.get('q', '').strip()
    show_all = request.args.get('all') == '1' and current_user.is_authenticated

    query = MenuItem.query
    if not show_all:
        query = query.filter_by(is_available=True)
    if category_id:
        query = query.filter_by(category_id=category_id)
    if diet == 'veg':
        query = query.filter_by(is_vegetarian=True)
    elif diet == 'vegan':
        query = query.filter_by(is_vegan=True)
    elif diet == 'gf':
        query = query.filter_by(is_gluten_free=True)
    if search:
        pattern = f'%{search}%'
        query = query.filter(or_(MenuItem.name.ilike(pattern), MenuItem.description.ilike(pattern)))

    items = query.order_by(MenuItem.category_id, MenuItem.name).all()
    categories = MenuCategory.query.order_by(MenuCategory.name).all()
    return render_template(
        'menu/list.html',
        items=items,
        categories=categories,
        selected_category=category_id,
        selected_diet=diet,
        search=search,
        show_all=show_all,
    )


@main_bp.route('/menu/new', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'manager')
def menu_item_create():
    categories = MenuCategory.query.order_by(MenuCategory.name).all()
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        price_raw = request.form.get('price', '0').strip()
        category_id = request.form.get('category_id', type=int)
        if not name or not category_id:
            flash('Item name and category are required.', 'warning')
            return render_template('menu/item_form.html', item=None, categories=categories)
        try:
            price = float(price_raw)
            if price < 0:
                raise ValueError
        except ValueError:
            flash('Please enter a valid non-negative price.', 'warning')
            return render_template('menu/item_form.html', item=None, categories=categories)

        item = MenuItem(
            name=name,
            description=request.form.get('description', '').strip(),
            price=round(price, 2),
            category_id=category_id,
            preparation_time=request.form.get('preparation_time', type=int) or 15,
            is_available=request.form.get('is_available') == 'on',
            is_vegetarian=request.form.get('is_vegetarian') == 'on',
            is_vegan=request.form.get('is_vegan') == 'on',
            is_gluten_free=request.form.get('is_gluten_free') == 'on',
        )
        db.session.add(item)
        db.session.commit()
        flash(f'Menu item "{item.name}" added successfully.', 'success')
        return redirect(url_for('main.menu_list', all=1))

    return render_template('menu/item_form.html', item=None, categories=categories)


@main_bp.route('/menu/<int:item_id>/edit', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'manager')
def menu_item_edit(item_id):
    item = db.get_or_404(MenuItem, item_id)
    categories = MenuCategory.query.order_by(MenuCategory.name).all()
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        category_id = request.form.get('category_id', type=int)
        try:
            price = float(request.form.get('price', item.price))
            if price < 0:
                raise ValueError
        except ValueError:
            flash('Please enter a valid non-negative price.', 'warning')
            return render_template('menu/item_form.html', item=item, categories=categories)

        if not name or not category_id:
            flash('Item name and category are required.', 'warning')
            return render_template('menu/item_form.html', item=item, categories=categories)

        item.name = name
        item.description = request.form.get('description', '').strip()
        item.price = round(price, 2)
        item.category_id = category_id
        item.preparation_time = request.form.get('preparation_time', type=int) or 15
        item.is_available = request.form.get('is_available') == 'on'
        item.is_vegetarian = request.form.get('is_vegetarian') == 'on'
        item.is_vegan = request.form.get('is_vegan') == 'on'
        item.is_gluten_free = request.form.get('is_gluten_free') == 'on'
        db.session.commit()
        flash(f'Menu item "{item.name}" updated.', 'success')
        return redirect(url_for('main.menu_list', all=1))

    return render_template('menu/item_form.html', item=item, categories=categories)


@main_bp.route('/menu/<int:item_id>/toggle', methods=['POST'])
@login_required
@role_required('admin', 'manager')
def menu_item_toggle(item_id):
    item = db.get_or_404(MenuItem, item_id)
    item.is_available = not item.is_available
    db.session.commit()
    state = 'available' if item.is_available else 'unavailable'
    flash(f'"{item.name}" marked as {state}.', 'info')
    return redirect(request.referrer or url_for('main.menu_list', all=1))


@main_bp.route('/menu/<int:item_id>/delete', methods=['POST'])
@login_required
@role_required('admin', 'manager')
def menu_item_delete(item_id):
    item = db.get_or_404(MenuItem, item_id)
    if item.order_items:
        item.is_available = False
        db.session.commit()
        flash(f'"{item.name}" has order history, so it was hidden instead of deleted.', 'warning')
    else:
        name = item.name
        db.session.delete(item)
        db.session.commit()
        flash(f'Menu item "{name}" deleted.', 'success')
    return redirect(url_for('main.menu_list', all=1))


@main_bp.route('/menu/categories', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'manager')
def menu_categories():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        desc = request.form.get('description', '').strip()
        if not name:
            flash('Category name is required.', 'warning')
        elif MenuCategory.query.filter_by(name=name).first():
            flash('Category already exists.', 'warning')
        else:
            db.session.add(MenuCategory(name=name, description=desc))
            db.session.commit()
            flash(f'Category "{name}" created.', 'success')
        return redirect(url_for('main.menu_categories'))

    categories = MenuCategory.query.order_by(MenuCategory.name).all()
    return render_template('menu/categories.html', categories=categories)


@main_bp.route('/menu/categories/<int:cat_id>/delete', methods=['POST'])
@login_required
@role_required('admin', 'manager')
def menu_category_delete(cat_id):
    cat = db.get_or_404(MenuCategory, cat_id)
    if cat.items:
        flash(f'Cannot delete "{cat.name}" while it contains menu items.', 'warning')
    else:
        db.session.delete(cat)
        db.session.commit()
        flash(f'Category "{cat.name}" deleted.', 'success')
    return redirect(url_for('main.menu_categories'))


# ---------------------------------------------------------------------------
# Table Management
# ---------------------------------------------------------------------------

@main_bp.route('/tables', methods=['GET', 'POST'])
@login_required
def tables_list():
    if request.method == 'POST':
        if not current_user.is_manager:
            flash('Only managers or admins can add tables.', 'danger')
            return redirect(url_for('main.tables_list'))
        table_number = request.form.get('table_number', '').strip().upper()
        capacity = request.form.get('capacity', type=int)
        location = request.form.get('location', 'Main Hall').strip()
        if not table_number or not capacity or capacity < 1:
            flash('Valid table number and positive capacity are required.', 'warning')
        elif Table.query.filter_by(table_number=table_number).first():
            flash(f'Table {table_number} already exists.', 'danger')
        else:
            db.session.add(Table(table_number=table_number, capacity=capacity, location=location))
            db.session.commit()
            flash(f'Table {table_number} added.', 'success')
        return redirect(url_for('main.tables_list'))

    tables = Table.query.order_by(Table.table_number).all()
    status_counts = {
        'available': sum(1 for t in tables if t.status == 'available'),
        'booked': sum(1 for t in tables if t.status == 'booked'),
        'occupied': sum(1 for t in tables if t.status == 'occupied'),
        'reserved': sum(1 for t in tables if t.status == 'reserved'),
    }
    return render_template('tables/list.html', tables=tables, status_counts=status_counts)


@main_bp.route('/tables/<int:table_id>/status', methods=['POST'])
@login_required
def table_update_status(table_id):
    table = db.get_or_404(Table, table_id)
    new_status = request.form.get('status', '')
    valid_statuses = [s[0] for s in Table.TABLE_STATUS]
    if new_status in valid_statuses:
        table.status = new_status
        db.session.commit()
        flash(f'Table {table.table_number} status updated to {new_status.title()}.', 'success')
    else:
        flash('Invalid table status.', 'warning')
    return redirect(url_for('main.tables_list'))


@main_bp.route('/tables/<int:table_id>/delete', methods=['POST'])
@login_required
@role_required('admin', 'manager')
def table_delete(table_id):
    table = db.get_or_404(Table, table_id)
    if table.bookings or table.orders:
        flash(f'Cannot delete Table {table.table_number} because it has booking or order history.', 'warning')
    else:
        num = table.table_number
        db.session.delete(table)
        db.session.commit()
        flash(f'Table {num} removed.', 'success')
    return redirect(url_for('main.tables_list'))


# ---------------------------------------------------------------------------
# Booking Management
# ---------------------------------------------------------------------------

@main_bp.route('/bookings')
@login_required
def bookings_list():
    status_filter = request.args.get('status', '').strip()
    date_filter = request.args.get('date', '').strip()

    query = Booking.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    if date_filter:
        try:
            d = datetime.strptime(date_filter, '%Y-%m-%d').date()
            query = query.filter_by(booking_date=d)
        except ValueError:
            pass

    bookings = query.order_by(Booking.booking_date.desc(), Booking.booking_time.desc()).all()
    return render_template(
        'bookings/list.html',
        bookings=bookings,
        status_choices=Booking.STATUS_CHOICES,
        status_filter=status_filter,
        date_filter=date_filter,
    )


@main_bp.route('/bookings/new', methods=['GET', 'POST'])
def booking_create():
    tables = Table.query.order_by(Table.capacity, Table.table_number).all()
    customers = Customer.query.order_by(Customer.first_name).all() if current_user.is_authenticated else []

    if request.method == 'POST':
        table_id = request.form.get('table_id', type=int)
        guests = request.form.get('number_of_guests', type=int)
        date_str = request.form.get('booking_date', '')
        time_str = request.form.get('booking_time', '')
        special_requests = request.form.get('special_requests', '').strip()

        # Resolve or create customer
        customer_id = request.form.get('customer_id', type=int)
        if not customer_id:
            fn = request.form.get('first_name', '').strip()
            ln = request.form.get('last_name', '').strip() or '-'
            phone = request.form.get('phone', '').strip()
            email = request.form.get('email', '').strip()
            if not fn or not phone:
                flash('Please select an existing customer or enter name and phone.', 'warning')
                return render_template('bookings/form.html', tables=tables, customers=customers,
                                       default_date=date.today().isoformat())
            customer = Customer.query.filter_by(phone=phone).first()
            if not customer:
                customer = Customer(first_name=fn, last_name=ln, phone=phone, email=email)
                db.session.add(customer)
                db.session.flush()
            customer_id = customer.id

        try:
            b_date = datetime.strptime(date_str, '%Y-%m-%d').date()
            b_time = datetime.strptime(time_str, '%H:%M').time()
        except ValueError:
            flash('Please provide a valid booking date and time.', 'warning')
            return render_template('bookings/form.html', tables=tables, customers=customers,
                                   default_date=date.today().isoformat())

        table = db.session.get(Table, table_id) if table_id else None
        if not table or not guests or guests < 1:
            flash('Please select a valid table and guest count.', 'warning')
            return render_template('bookings/form.html', tables=tables, customers=customers,
                                   default_date=date.today().isoformat())

        if guests > table.capacity:
            flash(f'Table {table.table_number} seats up to {table.capacity} guests.', 'warning')
            return render_template('bookings/form.html', tables=tables, customers=customers,
                                   default_date=date.today().isoformat())

        # Check conflict for same table & date within ±1 hour
        existing = Booking.query.filter(
            Booking.table_id == table.id,
            Booking.booking_date == b_date,
            Booking.status.in_(['pending', 'confirmed']),
        ).all()
        proposed_dt = datetime.combine(b_date, b_time)
        for ex in existing:
            ex_dt = datetime.combine(ex.booking_date, ex.booking_time)
            if abs((proposed_dt - ex_dt).total_seconds()) < 3600:
                flash(f'Table {table.table_number} is already booked near that time ({ex.booking_time.strftime("%H:%M")}).', 'danger')
                return render_template('bookings/form.html', tables=tables, customers=customers,
                                       default_date=date.today().isoformat())

        booking = Booking(
            customer_id=customer_id,
            table_id=table.id,
            booking_date=b_date,
            booking_time=b_time,
            number_of_guests=guests,
            special_requests=special_requests,
            status='confirmed' if current_user.is_authenticated else 'pending',
        )
        if b_date == date.today() and table.status == 'available':
            table.status = 'booked'
        db.session.add(booking)
        db.session.commit()

        flash(f'Table {table.table_number} booked for {b_date.strftime("%b %d, %Y")} at {b_time.strftime("%I:%M %p")}!', 'success')
        if current_user.is_authenticated:
            return redirect(url_for('main.bookings_list'))
        return redirect(url_for('main.index'))

    return render_template('bookings/form.html', tables=tables, customers=customers,
                           default_date=date.today().isoformat())


@main_bp.route('/bookings/<int:booking_id>/status', methods=['POST'])
@login_required
def booking_update_status(booking_id):
    booking = db.get_or_404(Booking, booking_id)
    new_status = request.form.get('status', '')
    valid_statuses = [s[0] for s in Booking.STATUS_CHOICES]
    if new_status not in valid_statuses:
        flash('Invalid booking status.', 'warning')
        return redirect(url_for('main.bookings_list'))

    booking.status = new_status
    if new_status == 'confirmed' and booking.booking_date == date.today():
        booking.table.status = 'booked'
    elif new_status in ('completed', 'cancelled', 'no_show'):
        if booking.table.status in ('booked', 'reserved'):
            booking.table.status = 'available'
    db.session.commit()
    flash(f'Booking #{booking.id} updated to {new_status.replace("_", " ").title()}.', 'success')
    return redirect(url_for('main.bookings_list'))


# ---------------------------------------------------------------------------
# Customer Management
# ---------------------------------------------------------------------------

@main_bp.route('/customers')
@login_required
def customers_list():
    search = request.args.get('q', '').strip()
    query = Customer.query
    if search:
        pattern = f'%{search}%'
        query = query.filter(or_(
            Customer.first_name.ilike(pattern),
            Customer.last_name.ilike(pattern),
            Customer.phone.ilike(pattern),
            Customer.email.ilike(pattern),
        ))
    customers = query.order_by(Customer.created_at.desc()).all()
    return render_template('customers/list.html', customers=customers, search=search)


@main_bp.route('/customers/new', methods=['GET', 'POST'])
@login_required
def customer_create():
    if request.method == 'POST':
        fn = request.form.get('first_name', '').strip()
        ln = request.form.get('last_name', '').strip()
        phone = request.form.get('phone', '').strip()
        if not fn or not ln or not phone:
            flash('First name, last name, and phone are required.', 'warning')
            return render_template('customers/form.html', customer=None)
        customer = Customer(
            first_name=fn,
            last_name=ln,
            phone=phone,
            email=request.form.get('email', '').strip(),
            address=request.form.get('address', '').strip(),
        )
        db.session.add(customer)
        db.session.commit()
        flash(f'Customer {customer.full_name} added.', 'success')
        return redirect(url_for('main.customer_detail', customer_id=customer.id))
    return render_template('customers/form.html', customer=None)


@main_bp.route('/customers/<int:customer_id>')
@login_required
def customer_detail(customer_id):
    customer = db.get_or_404(Customer, customer_id)
    bookings = Booking.query.filter_by(customer_id=customer.id).order_by(Booking.booking_date.desc()).all()
    orders = Order.query.filter_by(customer_id=customer.id).order_by(Order.created_at.desc()).all()
    return render_template('customers/detail.html', customer=customer, bookings=bookings, orders=orders)


@main_bp.route('/customers/<int:customer_id>/edit', methods=['GET', 'POST'])
@login_required
def customer_edit(customer_id):
    customer = db.get_or_404(Customer, customer_id)
    if request.method == 'POST':
        fn = request.form.get('first_name', '').strip()
        ln = request.form.get('last_name', '').strip()
        phone = request.form.get('phone', '').strip()
        if not fn or not ln or not phone:
            flash('First name, last name, and phone are required.', 'warning')
            return render_template('customers/form.html', customer=customer)
        customer.first_name = fn
        customer.last_name = ln
        customer.phone = phone
        customer.email = request.form.get('email', '').strip()
        customer.address = request.form.get('address', '').strip()
        db.session.commit()
        flash(f'Customer {customer.full_name} updated.', 'success')
        return redirect(url_for('main.customer_detail', customer_id=customer.id))
    return render_template('customers/form.html', customer=customer)


# ---------------------------------------------------------------------------
# Order Processing
# ---------------------------------------------------------------------------

@main_bp.route('/orders')
@login_required
def orders_list():
    status_filter = request.args.get('status', '').strip()
    query = Order.query
    if status_filter:
        query = query.filter_by(status=status_filter)
    orders = query.order_by(Order.created_at.desc()).all()
    return render_template('orders/list.html', orders=orders,
                           status_choices=Order.ORDER_STATUS, status_filter=status_filter)


@main_bp.route('/orders/new', methods=['GET', 'POST'])
@login_required
def order_create():
    categories = MenuCategory.query.order_by(MenuCategory.name).all()
    menu_items = MenuItem.query.filter_by(is_available=True).order_by(MenuItem.name).all()
    tables = Table.query.order_by(Table.table_number).all()
    customers = Customer.query.order_by(Customer.first_name).all()

    if request.method == 'POST':
        table_id = request.form.get('table_id', type=int) or None
        customer_id = request.form.get('customer_id', type=int) or None
        notes = request.form.get('notes', '').strip()

        item_ids = request.form.getlist('item_id[]')
        quantities = request.form.getlist('quantity[]')
        instructions = request.form.getlist('instructions[]')

        order_lines = []
        for idx, raw_id in enumerate(item_ids):
            try:
                mid = int(raw_id)
                qty = int(quantities[idx]) if idx < len(quantities) else 1
                inst = instructions[idx].strip() if idx < len(instructions) else ''
            except (ValueError, TypeError):
                continue
            if qty > 0:
                mi = db.session.get(MenuItem, mid)
                if mi:
                    order_lines.append((mi, qty, inst))

        if not order_lines:
            flash('Please add at least one menu item to the order.', 'warning')
            return render_template('orders/create.html', categories=categories, menu_items=menu_items,
                                   tables=tables, customers=customers)

        order = Order(
            order_number=generate_order_number(),
            customer_id=customer_id,
            table_id=table_id,
            status='pending',
            payment_status='pending',
            notes=notes,
            created_by=current_user.id,
        )
        db.session.add(order)
        db.session.flush()

        for mi, qty, inst in order_lines:
            db.session.add(OrderItem(
                order_id=order.id,
                menu_item_id=mi.id,
                quantity=qty,
                price=mi.price,
                special_instructions=inst,
            ))

        db.session.flush()
        order.recalculate_total()

        if table_id:
            table = db.session.get(Table, table_id)
            if table:
                table.status = 'occupied'

        db.session.commit()
        flash(f'Order {order.order_number} created and sent to the kitchen!', 'success')
        return redirect(url_for('main.order_detail', order_id=order.id))

    return render_template('orders/create.html', categories=categories, menu_items=menu_items,
                           tables=tables, customers=customers)


@main_bp.route('/orders/<int:order_id>')
@login_required
def order_detail(order_id):
    order = db.get_or_404(Order, order_id)
    return render_template('orders/detail.html', order=order, status_choices=Order.ORDER_STATUS)


@main_bp.route('/orders/<int:order_id>/status', methods=['POST'])
@login_required
def order_update_status(order_id):
    order = db.get_or_404(Order, order_id)
    new_status = request.form.get('status', '')
    valid_statuses = [s[0] for s in Order.ORDER_STATUS]
    if new_status not in valid_statuses:
        flash('Invalid order status.', 'warning')
        return redirect(request.referrer or url_for('main.order_detail', order_id=order.id))

    order.status = new_status
    if new_status == 'completed':
        order.completed_at = utcnow()
        if order.table:
            order.table.status = 'available'
    elif new_status == 'cancelled':
        if order.table and order.table.status == 'occupied':
            order.table.status = 'available'
    db.session.commit()
    flash(f'Order {order.order_number} marked as {new_status.title()}.', 'success')
    return redirect(request.referrer or url_for('main.order_detail', order_id=order.id))


# ---------------------------------------------------------------------------
# Kitchen Display System (KDS)
# ---------------------------------------------------------------------------

@main_bp.route('/kitchen')
@login_required
def kitchen_display():
    active_orders = Order.query.filter(
        Order.status.in_(['pending', 'confirmed', 'preparing', 'ready'])
    ).order_by(Order.created_at.asc()).all()

    columns = {
        'pending': [o for o in active_orders if o.status in ('pending', 'confirmed')],
        'preparing': [o for o in active_orders if o.status == 'preparing'],
        'ready': [o for o in active_orders if o.status == 'ready'],
    }
    return render_template('kitchen/display.html', columns=columns, now=utcnow())


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

@main_bp.route('/settings', methods=['GET', 'POST'])
@login_required
@role_required('admin', 'manager')
def settings():
    keys = [
        ('restaurant_name', 'Restaurant Name'),
        ('tagline', 'Tagline'),
        ('address', 'Address'),
        ('phone', 'Phone'),
        ('email', 'Email'),
        ('opening_hours', 'Opening Hours'),
        ('tax_rate', 'Tax Rate (%)'),
        ('currency_symbol', 'Currency Symbol'),
        ('gst_number', 'GST / Tax ID'),
    ]
    if request.method == 'POST':
        for key, label in keys:
            val = request.form.get(key, '').strip()
            if val:
                RestaurantSetting.set_value(key, val, label)
        db.session.commit()
        flash('Restaurant settings saved successfully.', 'success')
        return redirect(url_for('main.settings'))

    values = {k: RestaurantSetting.get_value(k, '') for k, _ in keys}
    return render_template('settings.html', fields=keys, values=values)


# ---------------------------------------------------------------------------
# JSON API for Dashboard Charts
# ---------------------------------------------------------------------------

@main_bp.route('/api/analytics/sales')
@login_required
def api_sales_data():
    days = request.args.get('days', 7, type=int)
    today = date.today()
    labels = []
    revenue = []
    order_counts = []

    for i in range(days - 1, -1, -1):
        d = today - timedelta(days=i)
        d_start = datetime.combine(d, time.min)
        d_end = datetime.combine(d, time.max)
        rev = db.session.query(func.coalesce(func.sum(Invoice.final_amount), 0.0)).filter(
            Invoice.payment_status == 'paid',
            Invoice.paid_at.between(d_start, d_end),
        ).scalar() or 0.0
        cnt = Order.query.filter(Order.created_at.between(d_start, d_end)).count()
        labels.append(d.strftime('%b %d'))
        revenue.append(round(float(rev), 2))
        order_counts.append(cnt)

    # Top 5 selling menu items
    top_items = db.session.query(
        MenuItem.name,
        func.sum(OrderItem.quantity).label('qty'),
    ).join(OrderItem, OrderItem.menu_item_id == MenuItem.id) \
     .group_by(MenuItem.name) \
     .order_by(func.sum(OrderItem.quantity).desc()) \
     .limit(5).all()

    return jsonify({
        'labels': labels,
        'revenue': revenue,
        'orders': order_counts,
        'top_items': {
            'labels': [row[0] for row in top_items],
            'data': [int(row[1]) for row in top_items],
        },
    })
