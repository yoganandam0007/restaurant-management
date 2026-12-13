"""Flask application factory for the Restaurant Management System."""

import os
from flask import Flask, render_template
from flask_bcrypt import Bcrypt
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

from config import Config
from app.models import db, User

bcrypt = Bcrypt()
login_manager = LoginManager()
csrf = CSRFProtect()

login_manager.login_view = 'auth.login'
login_manager.login_message = 'Please log in to continue.'
login_manager.login_message_category = 'info'


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Ensure instance directory exists for SQLite fallback
    os.makedirs(app.instance_path, exist_ok=True)

    # Initialize extensions
    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Register blueprints
    from app.auth import auth_bp
    from app.routes import main_bp
    from app.billing import billing_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(billing_bp)

    # Template context processor for restaurant branding & helpers
    @app.context_processor
    def inject_globals():
        from app.utils import get_restaurant_info
        try:
            info = get_restaurant_info()
        except Exception:
            info = {
                'name': 'Saffron & Spice Bistro',
                'tagline': 'Fresh Flavors, Warm Hospitality',
                'address': '42 MG Road, Bengaluru',
                'phone': '+91 96000 95045',
                'email': 'contact@saffronbistro.example',
                'hours': '11:00 AM – 11:00 PM Daily',
                'tax_rate': 5.0,
                'currency': '₹',
                'gst_number': '29ABCDE1234F1Z5',
            }
        return {'restaurant': info}

    # Custom error pages
    @app.errorhandler(403)
    def forbidden(e):
        return render_template('error.html', code=403, title='Access Denied',
                               message='You do not have permission to view this resource.'), 403

    @app.errorhandler(404)
    def not_found(e):
        return render_template('error.html', code=404, title='Page Not Found',
                               message='The page you requested could not be found.'), 404

    @app.errorhandler(500)
    def server_error(e):
        db.session.rollback()
        return render_template('error.html', code=500, title='Server Error',
                               message='Something went wrong on our end. Please try again.'), 500

    # Create tables if running in non-test context on fresh DB
    with app.app_context():
        db.create_all()

    return app
