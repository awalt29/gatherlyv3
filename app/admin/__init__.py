from flask import Flask
from flask_admin import Admin
from flask_admin.contrib.sqla import ModelView
from flask_admin.base import BaseView, expose
from flask import request, redirect, url_for, flash, session, render_template, jsonify
from app import db
from app.models import Planner, Event, Guest, Contact, GuestState, Availability, ContactPreference
import logging

logger = logging.getLogger(__name__)

class SecureModelView(ModelView):
    """Base model view with authentication"""
    
    def is_accessible(self):
        return session.get('admin_logged_in', False)
    
    def inaccessible_callback(self, name, **kwargs):
        return redirect('/admin/login/')

class PlannerView(SecureModelView):
    """Custom view for Planners"""
    column_list = ['id', 'phone_number', 'name', 'workflow_stage', 'created_at']
    column_searchable_list = ['phone_number', 'name']
    column_filters = ['workflow_stage', 'created_at']
    column_sortable_list = ['id', 'phone_number', 'name', 'created_at']
    column_labels = {
        'phone_number': 'Phone',
        'workflow_stage': 'Stage',
        'created_at': 'Created'
    }
    
    def __init__(self, session):
        super(PlannerView, self).__init__(Planner, session, name='Users', endpoint='planners')

class EventView(SecureModelView):
    """Custom view for Events"""
    column_list = ['id', 'planner_id', 'title', 'workflow_stage', 'status', 'created_at']
    column_searchable_list = ['title']
    column_filters = ['workflow_stage', 'status', 'created_at']
    column_sortable_list = ['id', 'title', 'created_at']
    column_labels = {
        'planner_id': 'Planner ID',
        'workflow_stage': 'Stage',
        'created_at': 'Created'
    }
    
    def __init__(self, session):
        super(EventView, self).__init__(Event, session, name='Events', endpoint='events')

class GuestView(SecureModelView):
    """Custom view for Guests"""
    column_list = ['id', 'name', 'phone_number', 'event_id', 'availability_provided', 'rsvp_status', 'created_at']
    column_searchable_list = ['name', 'phone_number']
    column_filters = ['availability_provided', 'rsvp_status', 'created_at']
    column_labels = {
        'phone_number': 'Phone',
        'event_id': 'Event ID',
        'availability_provided': 'Availability',
        'rsvp_status': 'RSVP',
        'created_at': 'Created'
    }
    
    def __init__(self, session):
        super(GuestView, self).__init__(Guest, session, name='Guests', endpoint='guests')

class ContactView(SecureModelView):
    """Custom view for Contacts"""
    column_list = ['id', 'name', 'phone_number', 'planner_id', 'created_at']
    column_searchable_list = ['name', 'phone_number']
    column_filters = ['created_at']
    column_labels = {
        'phone_number': 'Phone',
        'planner_id': 'Planner ID',
        'created_at': 'Created'
    }
    
    def __init__(self, session):
        super(ContactView, self).__init__(Contact, session, name='Contacts', endpoint='contacts')

class ContactPreferenceView(SecureModelView):
    """Custom view for Contact Preferences"""
    column_list = ['id', 'contact_id', 'event_id', 'preference_text', 'preference_category', 'created_at']
    column_searchable_list = ['preference_text']
    column_filters = ['preference_category', 'created_at']
    column_labels = {
        'contact_id': 'Contact ID',
        'event_id': 'Event ID',
        'preference_text': 'Preference',
        'preference_category': 'Category',
        'created_at': 'Created'
    }
    
    def __init__(self, session):
        super(ContactPreferenceView, self).__init__(ContactPreference, session, name='Contact Preferences', endpoint='contactpreferences')

class DatabaseManagementView(BaseView):
    """Database management operations"""
    
    def is_accessible(self):
        return session.get('admin_logged_in', False)
    
    def inaccessible_callback(self, name, **kwargs):
        return redirect('/admin/login/')
    
    @expose('/')
    def index(self):
        """Database management dashboard"""
        # Get basic stats
        stats = {
            'planners': Planner.query.count(),
            'events': Event.query.count(),
            'guests': Guest.query.count(),
            'contacts': Contact.query.count(),
            'guest_states': GuestState.query.count(),
            'availabilities': Availability.query.count(),
            'contact_preferences': ContactPreference.query.count()
        }
        
        return self.render('admin/database.html', stats=stats)
    
    @expose('/reset', methods=['POST'])
    def reset_database(self):
        """Reset entire database"""
        try:
            # Delete all records in reverse dependency order
            ContactPreference.query.delete()
            Availability.query.delete()
            GuestState.query.delete()
            Guest.query.delete()
            Contact.query.delete()
            Event.query.delete()
            Planner.query.delete()
            
            db.session.commit()
            
            logger.info("Database reset completed via admin")
            flash('Database reset successfully!', 'success')
            
        except Exception as e:
            db.session.rollback()
            logger.error(f"Database reset error: {e}")
            flash(f'Error resetting database: {str(e)}', 'error')
        
        return redirect(url_for('databasemanagement.index'))

class AdminLoginView(BaseView):
    """Admin login page"""
    
    @expose('/', methods=['GET', 'POST'])
    def login(self):
        if request.method == 'POST':
            password = request.form.get('password')
            admin_password = 'admin123'  # Simple password for now
            
            if password == admin_password:
                session['admin_logged_in'] = True
                flash('Logged in successfully!', 'success')
                return redirect('/admin/')
            else:
                flash('Invalid password!', 'error')
        
        return self.render('admin/login.html')

def create_admin(app):
    """Initialize Flask-Admin"""
    admin = Admin(app, name='Gatherly Admin', template_mode='bootstrap3', index_view=None)
    
    # Add model views
    admin.add_view(PlannerView(db.session))
    admin.add_view(EventView(db.session))
    admin.add_view(GuestView(db.session))
    admin.add_view(ContactView(db.session))
    admin.add_view(ContactPreferenceView(db.session))
    
    # Add custom views
    admin.add_view(DatabaseManagementView(name='Database', endpoint='databasemanagement'))
    admin.add_view(AdminLoginView(name='Login', endpoint='login'))
    
    return admin
