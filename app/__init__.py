from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_mail import Mail
from flask_socketio import SocketIO
from flask_migrate import Migrate
from config import config
import os

# Initialize extensions
db = SQLAlchemy()
login_manager = LoginManager()
mail = Mail()
socketio = SocketIO()
migrate = Migrate()

# Login manager configuration
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'info'

def create_app(config_name='default'):
    app = Flask(__name__)
    
    # Load configuration
    app.config.from_object(config[config_name])
    
    # Initialize extensions with app
    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)
    socketio.init_app(app, cors_allowed_origins="*")
    migrate.init_app(app, db)
    
    # Register blueprints
    from app.routes.auth_routes import auth_bp
    from app.routes.admin_routes import admin_bp
    from app.routes.customer_routes import customer_bp
    from app.routes.driver_routes import driver_bp
    from app.routes.api_routes import api_bp
    from app.routes.chat_routes import chat_bp
    from app.routes.payment_routes import payment_bp
    from app.routes.static_pages import static_pages_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(customer_bp, url_prefix='/customer')
    app.register_blueprint(driver_bp, url_prefix='/driver')
    app.register_blueprint(api_bp, url_prefix='/api')
    app.register_blueprint(chat_bp, url_prefix='/chat')
    app.register_blueprint(payment_bp, url_prefix='/payment')
    app.register_blueprint(static_pages_bp)
    
    # Create upload directories
    with app.app_context():
        upload_folder = app.config['UPLOAD_FOLDER']
        os.makedirs(os.path.join(upload_folder, 'drivers'), exist_ok=True)
        os.makedirs(os.path.join(upload_folder, 'customers'), exist_ok=True)
        os.makedirs(os.path.join(upload_folder, 'vehicles'), exist_ok=True)
        os.makedirs(os.path.join(upload_folder, 'chat'), exist_ok=True)
        os.makedirs(os.path.join(upload_folder, 'orders'), exist_ok=True)
    
    return app

from app import models