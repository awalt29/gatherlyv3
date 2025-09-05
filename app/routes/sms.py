from flask import Blueprint, request, Response
from twilio.twiml.messaging_response import MessagingResponse
from app.models import Planner, GuestState
from app.utils import normalize_phone_number
from app.handlers.name_collection_handler import NameCollectionHandler
from app.handlers.guest_collection_handler import GuestCollectionHandler
from app.handlers.date_collection_handler import DateCollectionHandler
from app.handlers.confirmation_menu_handler import ConfirmationMenuHandler
from app.handlers.activity_collection_handler import ActivityCollectionHandler
from app.handlers.final_confirmation_handler import FinalConfirmationHandler
from app.handlers.guest_availability_handler import GuestAvailabilityHandler
from app.handlers.availability_tracking_handler import AvailabilityTrackingHandler
from app.handlers.time_selection_handler import TimeSelectionHandler
from app.handlers.venue_selection_handler import VenueSelectionHandler
from app.services.global_command_service import GlobalCommandService
from app import db
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

sms_bp = Blueprint('sms', __name__)

@sms_bp.route('/webhook', methods=['POST'])
def sms_webhook():
    """Handle incoming SMS messages from Twilio"""
    try:
        # Get message data from Twilio
        from_number = request.form.get('From', '')
        message_body = request.form.get('Body', '').strip()
        
        # Normalize phone number
        try:
            normalized_phone = normalize_phone_number(from_number)
        except ValueError as e:
            logger.error(f"Invalid phone number {from_number}: {e}")
            return create_twiml_response("Sorry, there was an issue with your phone number.")
        
        # Route the message
        response_text = route_message(normalized_phone, message_body)
        
        return create_twiml_response(response_text)
        
    except Exception as e:
        logger.error(f"Error processing SMS: {e}")
        return create_twiml_response("Sorry, something went wrong. Please try again.")

def route_message(phone_number: str, message: str) -> str:
    """
    Route SMS messages using 'everyone is a planner by default' pattern.
    Phase 3: Now includes guest state handling and RSVP responses.
    """
    try:
        # 1. Check for active guest state first (Phase 3 functionality)
        guest_state = GuestState.find_active_state(phone_number)
        if guest_state:
            handler = GuestAvailabilityHandler()
            response = handler.handle_message(guest_state, message)
            return response
        
        # 2. Check for RSVP responses to completed events
        from app.handlers.rsvp_handler import RSVPHandler
        if RSVPHandler.is_potential_rsvp(phone_number, message):
            rsvp_handler = RSVPHandler()
            rsvp_response = rsvp_handler.handle_rsvp(phone_number, message)
            if rsvp_response:  # Successfully handled as RSVP
                return rsvp_response
        
        # 3. Default: Handle as planner (everyone is a planner unless responding to invitations)
        planner, is_new = get_or_create_planner(phone_number)
        
        # If this is a brand new user, show welcome message
        if is_new:
            return "Welcome to Gatherly! What's your name?"
        
        # 4. Check for global commands before routing to stage handlers
        global_command_service = GlobalCommandService()
        global_response = global_command_service.handle_global_command(message, planner)
        if global_response:
            return global_response
        
        # Handle special temporary state for adding guests during availability
        if planner.workflow_stage == 'adding_guest_during_availability':
            return global_command_service.handle_adding_guest_during_availability(planner, message)
        
        # Route based on workflow stage
        if planner.workflow_stage == 'collecting_name':
            handler = NameCollectionHandler()
            return handler.handle_message(planner, message)
        elif planner.workflow_stage == 'collecting_guests':
            handler = GuestCollectionHandler()
            return handler.handle_message(planner, message)
        elif planner.workflow_stage == 'collecting_dates':
            handler = DateCollectionHandler()
            return handler.handle_message(planner, message)
        elif planner.workflow_stage == 'manual_time_selection':
            handler = DateCollectionHandler()
            return handler.handle_message(planner, message)
        elif planner.workflow_stage == 'awaiting_confirmation':
            handler = ConfirmationMenuHandler()
            return handler.handle_message(planner, message)
        elif planner.workflow_stage == 'collecting_activity':
            handler = ActivityCollectionHandler()
            return handler.handle_message(planner, message)
        elif planner.workflow_stage == 'final_confirmation':
            handler = FinalConfirmationHandler()
            return handler.handle_message(planner, message)
        elif planner.workflow_stage == 'collecting_availability':
            handler = AvailabilityTrackingHandler()
            return handler.handle_message(planner, message)
        elif planner.workflow_stage == 'selecting_time':
            handler = TimeSelectionHandler()
            return handler.handle_message(planner, message)
        elif planner.workflow_stage == 'selecting_venue':
            handler = VenueSelectionHandler()
            return handler.handle_message(planner, message)
        elif planner.workflow_stage == 'idle':
            # Planner is idle (event completed), start new event planning
            planner.workflow_stage = 'collecting_guests'
            db.session.add(planner)
            db.session.commit()
            
            # Show guest collection interface
            contacts = planner.contacts
            if contacts:
                contact_list = ""
                for i, contact in enumerate(contacts, 1):
                    contact_list += f"{i}. {contact.name} ({contact.phone_number})\n"
                
                return f"""Let's plan your event.

Who's coming?

Contacts:
{contact_list}Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

Add one guest at a time.

💡 Commands:
- 'Remove contact'
- 'Restart'"""
            else:
                return """Let's plan your event.

Who's coming?

Add guests as: Name, Phone
(E.g., John Doe, 123-456-7890)

Add one guest at a time.

💡 Commands:
- 'Remove contact'
- 'Restart'"""
        else:
            # Default fallback for unknown stages
            return "Welcome to Gatherly! What's your name?"
            
    except Exception as e:
        logger.error(f"Error routing message: {e}")
        return "Sorry, something went wrong. Please try again."

def get_or_create_planner(phone_number: str) -> tuple[Planner, bool]:
    """Get existing planner or create new one. Returns (planner, is_new)"""
    planner = Planner.query.filter_by(phone_number=phone_number).first()
    
    if not planner:
        # Create new planner
        planner = Planner(
            phone_number=phone_number,
            workflow_stage='collecting_name'
        )
        planner.save()
        logger.info(f"Created new planner for {phone_number}")
        return planner, True
    
    return planner, False

def create_twiml_response(message: str) -> Response:
    """Create TwiML response for Twilio"""
    resp = MessagingResponse()
    resp.message(message)
    return Response(str(resp), mimetype='text/xml')
