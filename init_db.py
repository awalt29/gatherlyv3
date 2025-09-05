#!/usr/bin/env python3
"""
Database initialization script.
Creates all tables and sets up the database schema.
"""

import os
import sys
from app import create_app, db

def init_database():
    """Initialize the database with all tables"""
    print("Initializing database...")
    
    # Create app instance
    app = create_app('development')
    
    with app.app_context():
        try:
            # Drop all tables (for clean slate)
            print("Dropping existing tables...")
            db.drop_all()
            
            # Create all tables
            print("Creating tables...")
            db.create_all()
            
            print("✅ Database initialized successfully!")
            print(f"Database location: {app.config['SQLALCHEMY_DATABASE_URI']}")
            
        except Exception as e:
            print(f"❌ Error initializing database: {e}")
            sys.exit(1)

if __name__ == '__main__':
    init_database()
