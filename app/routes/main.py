from flask import Blueprint, render_template, request, jsonify
from app.models import Planner, Event, Guest, Contact, GuestState, Availability, ContactPreference
from app.utils import normalize_phone_number
from app.services.sms_service import SMSService
from app import db
import logging

logger = logging.getLogger(__name__)

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    """Landing page"""
    return render_template('index.html')

@main_bp.route('/signup', methods=['POST'])
def signup():
    """Handle phone number signup from landing page"""
    try:
        data = request.get_json()
        phone_number = data.get('phone', '').strip()
        
        if not phone_number:
            return jsonify({'success': False, 'message': 'Phone number is required'})
        
        # Normalize phone number
        try:
            normalized_phone = normalize_phone_number(phone_number)
        except ValueError as e:
            return jsonify({'success': False, 'message': str(e)})
        
        # Check if user already exists
        existing_planner = Planner.query.filter_by(phone_number=normalized_phone).first()
        if existing_planner:
            return jsonify({
                'success': False, 
                'message': 'This number is already registered. Text us directly to continue planning!'
            })
        
        # Send welcome SMS
        sms_service = SMSService()
        welcome_message = "🎉 Welcome to Gatherly!\n\nWhat's your name?"
        
        success = sms_service.send_sms(normalized_phone, welcome_message)
        
        if success:
            # Create planner record in collecting_name state
            new_planner = Planner(
                phone_number=normalized_phone,
                workflow_stage='collecting_name'
            )
            new_planner.save()
            
            return jsonify({
                'success': True, 
                'message': 'Welcome message sent! Check your phone.'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to send welcome message. Please check your phone number.'
            })
            
    except Exception as e:
        logger.error(f"Signup error: {e}")
        return jsonify({'success': False, 'message': 'Something went wrong. Please try again.'})

@main_bp.route('/health')
def health():
    """Health check endpoint"""
    return jsonify({'status': 'healthy'})

@main_bp.route('/reset-db', methods=['POST'])
def reset_database():
    """Reset database for testing - DEVELOPMENT ONLY"""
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
        
        logger.info("Database reset completed")
        return jsonify({
            'success': True,
            'message': 'Database reset successfully! You can now test as a new user.'
        })
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Database reset error: {e}")
        return jsonify({
            'success': False,
            'message': f'Database reset failed: {str(e)}'
        })
