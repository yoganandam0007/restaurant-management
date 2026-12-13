"""Idempotent seed script populating sample data for the Restaurant Management System."""

from datetime import date, time, timedelta, datetime, timezone
from app import create_app, bcrypt
from app.models import (
    db, User, Table, MenuCategory, MenuItem, Customer,
    Booking, Order, OrderItem, Invoice, RestaurantSetting,
)


def seed_database():
    app = create_app()
    with app.app_context():
        db.create_all()

        # 1. Restaurant Settings
        settings = [
            ('restaurant_name', 'Saffron & Spice Bistro', 'Display name of the restaurant'),
            ('tagline', 'Fresh Flavors, Warm Hospitality', 'Short hero tagline'),
            ('address', '42 MG Road, Bengaluru, Karnataka 560001', 'Full postal address'),
            ('phone', '+91 96000 95045', 'Primary contact phone'),
            ('email', 'contact@saffronbistro.example', 'Primary contact email'),
            ('opening_hours', '11:00 AM – 11:00 PM Daily', 'Operating hours'),
            ('tax_rate', '5.0', 'GST/Tax percentage applied to invoices'),
            ('currency_symbol', '₹', 'Currency symbol shown in UI and invoices'),
            ('gst_number', '29ABCDE1234F1Z5', 'Tax registration number'),
        ]
        for key, value, desc in settings:
            if not RestaurantSetting.query.filter_by(key=key).first():
                db.session.add(RestaurantSetting(key=key, value=value, description=desc))
        db.session.commit()

        # 2. Users (admin, manager, staff)
        users_data = [
            ('admin', 'admin@saffronbistro.example', 'admin123', 'admin'),
            ('manager', 'manager@saffronbistro.example', 'manager123', 'manager'),
            ('staff', 'staff@saffronbistro.example', 'staff123', 'staff'),
        ]
        for username, email, raw_pw, role in users_data:
            if not User.query.filter_by(username=username).first():
                hashed = bcrypt.generate_password_hash(raw_pw).decode('utf-8')
                db.session.add(User(username=username, email=email, password=hashed, role=role))
        db.session.commit()

        admin_user = User.query.filter_by(username='admin').first()

        # 3. Tables (12 tables across zones)
        tables_data = [
            ('T1', 2, 'available', 'Window'),
            ('T2', 2, 'occupied', 'Window'),
            ('T3', 4, 'available', 'Main Hall'),
            ('T4', 4, 'booked', 'Main Hall'),
            ('T5', 4, 'available', 'Main Hall'),
            ('T6', 6, 'occupied', 'Main Hall'),
            ('T7', 6, 'reserved', 'Patio'),
            ('T8', 4, 'available', 'Patio'),
            ('T9', 2, 'available', 'Patio'),
            ('T10', 8, 'available', 'Private Dining'),
            ('T11', 6, 'booked', 'Private Dining'),
            ('T12', 4, 'available', 'Rooftop'),
        ]
        for num, cap, status, loc in tables_data:
            if not Table.query.filter_by(table_number=num).first():
                db.session.add(Table(table_number=num, capacity=cap, status=status, location=loc))
        db.session.commit()

        # 4. Menu Categories (6 categories)
        categories_data = [
            ('Starters', 'Crispy bites and flavorful appetizers to begin your meal'),
            ('Soups & Salads', 'Fresh seasonal greens and comforting warm bowls'),
            ('Main Course', 'Signature curries, grills, and chef specials'),
            ('Breads & Rice', 'Freshly baked tandoor breads and aromatic biryanis'),
            ('Desserts', 'Indulgent sweet treats crafted in-house'),
            ('Beverages', 'Refreshing mocktails, coolers, teas, and coffee'),
        ]
        cat_map = {}
        for name, desc in categories_data:
            cat = MenuCategory.query.filter_by(name=name).first()
            if not cat:
                cat = MenuCategory(name=name, description=desc)
                db.session.add(cat)
                db.session.flush()
            cat_map[name] = cat
        db.session.commit()

        # 5. Menu Items (36 items)
        items_data = [
            # Starters
            ('Paneer Tikka', 'Char-grilled cottage cheese cubes marinated in spiced yogurt', 280, 'Starters', True, False, True, 15),
            ('Crispy Corn Pepper', 'Golden fried sweet corn tossed with crushed pepper and herbs', 210, 'Starters', True, True, True, 12),
            ('Chicken 65', 'Spicy South Indian crispy fried chicken bites with curry leaves', 310, 'Starters', False, False, True, 15),
            ('Veg Spring Rolls', 'Crispy rolls stuffed with spiced cabbage, carrot, and glass noodles', 190, 'Starters', True, True, False, 12),
            ('Mutton Seekh Kebab', 'Skewered minced lamb seasoned with roasted spices and mint', 390, 'Starters', False, False, True, 20),
            ('Hara Bhara Kebab', 'Pan-seared spinach, green pea, and potato patties', 220, 'Starters', True, True, True, 14),
            # Soups & Salads
            ('Roasted Tomato Basil Soup', 'Velvety heirloom tomato soup finished with fresh basil', 160, 'Soups & Salads', True, True, True, 10),
            ('Sweet Corn Veg Soup', 'Classic comforting corn broth with diced garden vegetables', 150, 'Soups & Salads', True, True, True, 10),
            ('Chicken Manchow Soup', 'Bold garlic-soy chicken soup topped with crispy noodles', 190, 'Soups & Salads', False, False, False, 12),
            ('Mediterranean Quinoa Salad', 'Quinoa, cucumber, olives, cherry tomatoes, and lemon dressing', 260, 'Soups & Salads', True, True, True, 8),
            ('Classic Caesar Salad', 'Crisp romaine, parmesan shavings, herb croutons, creamy dressing', 240, 'Soups & Salads', True, False, False, 8),
            ('Grilled Chicken Garden Salad', 'Herb-grilled chicken breast over mixed greens and vinaigrette', 310, 'Soups & Salads', False, False, True, 12),
            # Main Course
            ('Butter Chicken', 'Tandoori chicken simmered in rich velvety tomato-butter gravy', 420, 'Main Course', False, False, True, 22),
            ('Paneer Butter Masala', 'Soft paneer cubes in mildly spiced creamy tomato cashew sauce', 360, 'Main Course', True, False, True, 18),
            ('Dal Makhani', 'Slow-cooked black lentils finished with cream and clarified butter', 310, 'Main Course', True, False, True, 20),
            ('Palak Paneer', 'Fresh spinach purée tempered with garlic, cumin, and paneer', 340, 'Main Course', True, False, True, 18),
            ('Kadai Mushroom', 'Button mushrooms tossed with bell peppers in bold kadai masala', 320, 'Main Course', True, True, True, 18),
            ('Mutton Rogan Josh', 'Slow-braised Kashmiri lamb curry with aromatic whole spices', 490, 'Main Course', False, False, True, 28),
            ('Malabar Prawn Curry', 'Coastal coconut-milk prawn curry with kokum and curry leaves', 510, 'Main Course', False, False, True, 22),
            ('Chana Masala', 'Hearty chickpeas cooked in tangy onion-tomato spice blend', 270, 'Main Course', True, True, True, 15),
            # Breads & Rice
            ('Garlic Butter Naan', 'Tandoor-baked leavened flatbread brushed with garlic butter', 75, 'Breads & Rice', True, False, False, 6),
            ('Tandoori Roti', 'Whole wheat flatbread baked crisp in a clay oven', 45, 'Breads & Rice', True, True, False, 5),
            ('Hyderabadi Chicken Biryani', 'Layered basmati rice and spiced chicken slow-cooked with saffron', 390, 'Breads & Rice', False, False, True, 25),
            ('Subz Dum Biryani', 'Fragrant vegetable biryani served with chilled cucumber raita', 320, 'Breads & Rice', True, False, True, 22),
            ('Jeera Pulao', 'Steamed aged basmati rice tempered with toasted cumin seeds', 190, 'Breads & Rice', True, True, True, 10),
            ('Lachha Paratha', 'Flaky multi-layered whole wheat griddle bread', 70, 'Breads & Rice', True, False, False, 8),
            # Desserts
            ('Gulab Jamun', 'Warm milk-solid dumplings soaked in cardamom rose syrup', 140, 'Desserts', True, False, False, 6),
            ('Rasmalai', 'Delicate cottage cheese discs chilled in saffron pistachio milk', 170, 'Desserts', True, False, True, 6),
            ('Chocolate Lava Cake', 'Warm molten-center chocolate cake with vanilla ice cream', 230, 'Desserts', True, False, False, 12),
            ('Mango Sorbet', 'Refreshing Alphonso mango dairy-free frozen sorbet', 160, 'Desserts', True, True, True, 5),
            ('Filter Coffee Tiramisu', 'Signature fusion tiramisu layered with South Indian decoction', 250, 'Desserts', True, False, False, 8),
            # Beverages
            ('Fresh Lime Soda', 'Zesty sparkling lime cooler (sweet, salted, or mixed)', 110, 'Beverages', True, True, True, 4),
            ('Classic Mango Lassi', 'Thick creamy yogurt smoothie blended with ripe mangoes', 140, 'Beverages', True, False, True, 5),
            ('Mint Cucumber Mojito', 'Non-alcoholic mojito muddled with fresh mint and cucumber', 150, 'Beverages', True, True, True, 5),
            ('Masala Chai', 'Traditional spiced milk tea brewed with ginger and cardamom', 80, 'Beverages', True, False, True, 6),
            ('Cold Brew Iced Coffee', 'Slow-steeped dark roast served chilled over ice', 160, 'Beverages', True, True, True, 4),
        ]
        for name, desc, price, cat_name, is_veg, is_vegan, is_gf, prep in items_data:
            if not MenuItem.query.filter_by(name=name).first():
                db.session.add(MenuItem(
                    name=name,
                    description=desc,
                    price=float(price),
                    category_id=cat_map[cat_name].id,
                    is_available=True,
                    is_vegetarian=is_veg,
                    is_vegan=is_vegan,
                    is_gluten_free=is_gf,
                    preparation_time=prep,
                ))
        db.session.commit()

        # 6. Customers (only seed if empty)
        if Customer.query.count() == 0:
            customers_data = [
                ('Aarav', 'Sharma', '9876543210', 'aarav.sharma@example.com', 'Indiranagar, Bengaluru'),
                ('Priya', 'Nair', '9845012345', 'priya.nair@example.com', 'Koramangala, Bengaluru'),
                ('Rohan', 'Patel', '9900112233', 'rohan.patel@example.com', 'Jayanagar, Bengaluru'),
                ('Ananya', 'Iyer', '9741234567', 'ananya.iyer@example.com', 'Malleshwaram, Bengaluru'),
                ('Vikram', 'Reddy', '9880987654', 'vikram.reddy@example.com', 'Whitefield, Bengaluru'),
                ('Sneha', 'Kulkarni', '9611223344', 'sneha.k@example.com', 'HSR Layout, Bengaluru'),
                ('Karthik', 'Menon', '9986554433', 'karthik.m@example.com', 'JP Nagar, Bengaluru'),
                ('Meera', 'Joshi', '9739887766', 'meera.j@example.com', 'Sadashivanagar, Bengaluru'),
            ]
            for fn, ln, phone, email, addr in customers_data:
                db.session.add(Customer(first_name=fn, last_name=ln, phone=phone, email=email, address=addr))
            db.session.commit()

        customers = Customer.query.all()
        tables = Table.query.all()
        menu_items = MenuItem.query.all()

        # 7. Bookings (only seed if empty)
        if Booking.query.count() == 0 and customers and tables:
            today = date.today()
            sample_bookings = [
                (customers[0].id, tables[3].id, today, time(19, 30), 4, 'Window preferred if free', 'confirmed'),
                (customers[1].id, tables[10].id, today, time(20, 0), 6, 'Birthday celebration cake', 'confirmed'),
                (customers[2].id, tables[6].id, today, time(20, 30), 5, 'Quiet patio corner', 'pending'),
                (customers[3].id, tables[2].id, today + timedelta(days=1), time(13, 0), 3, 'High chair needed', 'confirmed'),
                (customers[4].id, tables[9].id, today + timedelta(days=2), time(19, 0), 8, 'Corporate team dinner', 'pending'),
                (customers[5].id, tables[0].id, today - timedelta(days=1), time(18, 30), 2, '', 'completed'),
            ]
            for cid, tid, bdate, btime, guests, req, status in sample_bookings:
                db.session.add(Booking(
                    customer_id=cid, table_id=tid, booking_date=bdate,
                    booking_time=btime, number_of_guests=guests,
                    special_requests=req, status=status,
                ))
            db.session.commit()

        # 8. Orders & Invoices across the last 7 days (for realistic dashboard charts!)
        if Order.query.count() == 0 and customers and tables and menu_items:
            now = datetime.now(timezone.utc).replace(tzinfo=None)
            sample_orders = [
                (0, 0, 'completed', 'paid', 'card', 6, [('Butter Chicken', 2), ('Garlic Butter Naan', 4), ('Classic Mango Lassi', 2)]),
                (1, 2, 'completed', 'paid', 'upi', 5, [('Paneer Butter Masala', 2), ('Dal Makhani', 1), ('Tandoori Roti', 5), ('Gulab Jamun', 3)]),
                (2, 4, 'completed', 'paid', 'cash', 4, [('Hyderabadi Chicken Biryani', 2), ('Chicken 65', 1), ('Fresh Lime Soda', 2)]),
                (3, 7, 'completed', 'paid', 'upi', 3, [('Mutton Rogan Josh', 1), ('Jeera Pulao', 2), ('Garlic Butter Naan', 2), ('Rasmalai', 2)]),
                (4, 9, 'completed', 'paid', 'card', 2, [('Malabar Prawn Curry', 2), ('Subz Dum Biryani', 2), ('Paneer Tikka', 2), ('Mint Cucumber Mojito', 4)]),
                (5, 3, 'completed', 'paid', 'online', 1, [('Kadai Mushroom', 1), ('Palak Paneer', 1), ('Lachha Paratha', 4), ('Chocolate Lava Cake', 2)]),
                (6, 1, 'preparing', 'pending', None, 0, [('Chicken 65', 1), ('Hyderabadi Chicken Biryani', 1), ('Cold Brew Iced Coffee', 2)]),
                (7, 5, 'ready', 'pending', None, 0, [('Paneer Tikka', 2), ('Dal Makhani', 1), ('Garlic Butter Naan', 4), ('Masala Chai', 3)]),
                (0, 11, 'pending', 'pending', None, 0, [('Mediterranean Quinoa Salad', 1), ('Chana Masala', 1), ('Mango Sorbet', 1)]),
            ]
            item_by_name = {m.name: m for m in menu_items}
            tax_rate = 5.0

            for idx, (c_idx, t_idx, status, pay_status, pay_method, days_ago, lines) in enumerate(sample_orders, start=1):
                created = now - timedelta(days=days_ago, hours=idx % 4)
                order_num = f'ORD-{created.strftime("%Y%m%d")}-{idx:04d}'
                order = Order(
                    order_number=order_num,
                    customer_id=customers[c_idx].id,
                    table_id=tables[t_idx].id,
                    status=status,
                    payment_status=pay_status,
                    payment_method=pay_method,
                    created_by=admin_user.id if admin_user else None,
                    created_at=created,
                    completed_at=created + timedelta(minutes=45) if status == 'completed' else None,
                )
                db.session.add(order)
                db.session.flush()

                total = 0.0
                for item_name, qty in lines:
                    mi = item_by_name.get(item_name)
                    if mi:
                        db.session.add(OrderItem(
                            order_id=order.id,
                            menu_item_id=mi.id,
                            quantity=qty,
                            price=mi.price,
                        ))
                        total += mi.price * qty
                order.total_amount = round(total, 2)

                if status == 'completed':
                    tax = round(total * (tax_rate / 100.0), 2)
                    final = round(total + tax, 2)
                    inv = Invoice(
                        invoice_number=f'INV-{created.strftime("%Y%m%d")}-{idx:04d}',
                        order_id=order.id,
                        total_amount=order.total_amount,
                        tax_amount=tax,
                        discount_amount=0.0,
                        final_amount=final,
                        payment_method=pay_method,
                        payment_status=pay_status,
                        issued_at=created + timedelta(minutes=40),
                        paid_at=created + timedelta(minutes=45) if pay_status == 'paid' else None,
                    )
                    db.session.add(inv)
            db.session.commit()

        print('Database seeded successfully!')
        print(f'  Users: {User.query.count()}')
        print(f'  Tables: {Table.query.count()}')
        print(f'  Categories: {MenuCategory.query.count()}')
        print(f'  Menu Items: {MenuItem.query.count()}')
        print(f'  Customers: {Customer.query.count()}')
        print(f'  Bookings: {Booking.query.count()}')
        print(f'  Orders: {Order.query.count()}')
        print(f'  Invoices: {Invoice.query.count()}')


if __name__ == '__main__':
    seed_database()
