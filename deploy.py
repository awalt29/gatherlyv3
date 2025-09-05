#!/usr/bin/env python3
"""
Deployment script for Railway
Initializes the database and sets up admin user
"""

import os
from app import create_app, db
from app.models import Planner

def init_production_db():
    """Initialize the production database"""
    app = create_app('production')
    
    with app.app_context():
        # Create all tables
        db.create_all()
        print("✅ Database tables created")
        
        # Check if we need to create an admin user
        admin_phone = os.environ.get('ADMIN_PHONE')
        if admin_phone:
            existing_admin = Planner.query.filter_by(phone_number=admin_phone).first()
            if not existing_admin:
                admin = Planner(
                    phone_number=admin_phone,
                    name='Admin',
                    workflow_stage='idle'
                )
                db.session.add(admin)
                db.session.commit()
                print(f"✅ Admin user created for {admin_phone}")
            else:
                print(f"✅ Admin user already exists for {admin_phone}")
        
        print("🚀 Database initialization complete!")

if __name__ == '__main__':
    init_production_db()
