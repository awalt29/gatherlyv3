import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Initialize extensions
db = SQLAlchemy()
migrate = Migrate()

def create_app(config_name='development'):
    app = Flask(__name__)
    
    # Configuration
    if config_name == 'production':
        app.config.from_object('config.ProductionConfig')
    else:
        app.config.from_object('config.DevelopmentConfig')
    
    # Initialize extensions with app
    db.init_app(app)
    migrate.init_app(app, db)
    
    # Import models to register them with SQLAlchemy
    from app.models import Planner, Event, Guest, Contact, GuestState, Availability, ContactPreference
    
    # Register blueprints
    from app.routes.main import main_bp
    from app.routes.sms import sms_bp
    
    app.register_blueprint(main_bp)
    app.register_blueprint(sms_bp, url_prefix='/sms')
    
    # Initialize admin
    from app.admin import create_admin
    create_admin(app)
    
    # Create database tables
    with app.app_context():
        db.create_all()
    
    return app
