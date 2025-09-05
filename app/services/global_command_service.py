from typing import Optional
import logging
from app import db
from app.models import Planner, Event, Guest, Contact
from app.services.sms_service import SMSService
from app.services.ai_service import AIService

logger = logging.getLogger(__name__)

class GlobalCommandService:
    """Service for handling global commands available across workflow stages"""
    
    def __init__(self):
        """Initialize with AI and SMS services"""
        self.ai_service = AIService()
        self.sms_service = SMSService()
    
    def handle_global_command(self, message: str, planner: Planner) -> Optional[str]:
        """
        Handle global commands if the message matches one.
        
        Args:
            message: User's message
            planner: Planner instance
            
        Returns:
            Response message if command was handled, None otherwise
        """
        message_lower = message.lower().strip()
        
        # Restart command - available from any stage
        if message_lower in ['restart', 'reset']:
            return self._handle_restart_command(planner)
        
        # Add guest command - available after availability requests go out
        if message_lower in ['add guest', 'add']:
            return self._handle_add_guest_command(planner)
        
        # Remind command - during collecting_availability or manual_time_selection
        if planner.workflow_stage in ['collecting_availability', 'manual_time_selection'] and message_lower in ['remind', 'remind guests']:
            return self._handle_remind_command(planner)
        
        return None
    
    def _handle_restart_command(self, planner: Planner) -> str:
        """Handle restart command - resets to guest collection"""
        try:
            # Get current event and clear all guests
            # If planner is in idle state, we need to find the most recent event
            if planner.workflow_stage == 'idle':
                from app.models.event import Event
                event = Event.query.filter_by(planner_id=planner.id).order_by(Event.created_at.desc()).first()
                if not event:
                    # No events found, create a new one
                    event = planner.get_or_create_active_event()
            else:
                event = planner.get_or_create_active_event()
            
            # Use bulk delete to remove all guests for this event
            from app.models import Guest, GuestState
            guest_count = Guest.query.filter_by(event_id=event.id).count()
            Guest.query.filter_by(event_id=event.id).delete()
            
            # Clean up any active guest states for this event
            guest_state_count = GuestState.query.filter_by(event_id=event.id).count()
            GuestState.query.filter_by(event_id=event.id).delete()
            
            # Reset event workflow stage and clear workflow data
            event.workflow_stage = 'collecting_guests'
            event.workflow_data = {}
            event.status = 'planning'  # Reset status to planning
            event.invitations_sent = False  # Reset invitations flag
            db.session.add(event)
            
            # Reset planner to guest collection stage
            planner.workflow_stage = 'collecting_guests'
            db.session.add(planner)
            db.session.commit()
            
            logger.info(f"Planner {planner.id} restarted workflow - cleared {guest_count} guests and {guest_state_count} guest states")
            
            # Show guest collection interface
            contacts = planner.contacts
            if contacts:
                contact_list = ""
                for i, contact in enumerate(contacts, 1):
                    contact_list += f"{i}. {contact.name} ({contact.phone_number})\n"
                
                return f"""Let's plan your event.

Who's coming?

Contacts:
{contact_list}
Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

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
                
        except Exception as e:
            db.session.rollback()  # Rollback any partial changes
            logger.error(f"Error handling restart command: {e}")
            return "Sorry, something went wrong with the restart. Please try again."
    
    def _handle_add_guest_command(self, planner: Planner) -> str:
        """Handle add guest command - available after availability requests go out"""
        try:
            event = planner.get_or_create_active_event()
            
            # Check if availability requests have been sent (event has progressed beyond confirmation)
            availability_stages = ['collecting_availability', 'selecting_time', 'collecting_activity', 'selecting_venue', 'final_confirmation']
            
            if planner.workflow_stage not in availability_stages:
                return "You can only add guests after availability requests have been sent. Complete your event setup first."
            
            # Store the current stage to return to after adding guest
            event.set_workflow_data('previous_stage_before_adding_guest', planner.workflow_stage)
            
            # Switch to a temporary state to collect new guest
            planner.workflow_stage = 'adding_guest_during_availability'
            db.session.add(planner)
            db.session.add(event)
            db.session.commit()
            
            logger.info(f"Planner {planner.id} adding guest from stage {event.get_workflow_data('previous_stage_before_adding_guest')}")
            
            # Get planner's contacts for selection
            contacts = planner.contacts
            if contacts:
                contact_list = ""
                for i, contact in enumerate(contacts, 1):
                    contact_list += f"{i}. {contact.name} ({contact.phone_number})\n"
                
                return f"""➕ Adding a new guest to your event.

Contacts:
{contact_list}Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

Add one guest at a time.

Or type 'cancel' to return to availability tracking."""
            else:
                return """➕ Adding a new guest to your event.

Enter their details as: Name, Phone
(E.g., Jane Smith, 555-123-4567)

Or type 'cancel' to return to availability tracking."""
            
        except Exception as e:
            logger.error(f"Error handling add guest command: {e}")
            return "Sorry, something went wrong. Please try again."
    
    def _handle_remind_command(self, planner: Planner) -> str:
        """Handle remind command - sends reminders to guests who haven't responded"""
        try:
            event = planner.get_or_create_active_event()
            
            # Double-check that we're in the right state
            if planner.workflow_stage not in ['collecting_availability', 'manual_time_selection']:
                return "Reminders can only be sent while collecting availability responses."
            
            # Find guests who haven't responded yet
            pending_guests = Guest.query.filter_by(
                event_id=event.id,
                availability_provided=False
            ).all()
            
            if not pending_guests:
                return """✅ All guests have already responded!

Commands:
• '1' - Pick a time with current responses"""
            
            # Send reminders
            reminder_count = 0
            for guest in pending_guests:
                try:
                    reminder_message = f"""⏰ Friendly Reminder

{event.planner.name} wants to hang out and is awaiting your response!"""

                    success = self.sms_service.send_sms(guest.phone_number, reminder_message)
                    if success:
                        reminder_count += 1
                        logger.info(f"Sent reminder to guest {guest.name} ({guest.phone_number})")
                    else:
                        logger.warning(f"Failed to send reminder to guest {guest.name}")
                        
                except Exception as e:
                    logger.error(f"Error sending reminder to guest {guest.name}: {e}")
            
            if reminder_count > 0:
                return f"""📱 Sent reminders to {reminder_count} guest{'s' if reminder_count != 1 else ''}.

Commands:
• '1' - Pick a time with current responses
• 'remind' - Send more reminders"""
            else:
                return """❌ Failed to send reminders. Please try again later.

Commands:
• '1' - Pick a time with current responses"""
                
        except Exception as e:
            logger.error(f"Error handling remind command: {e}")
            return "Sorry, something went wrong sending reminders. Please try again."
    
    def handle_adding_guest_during_availability(self, planner: Planner, message: str) -> str:
        """Handle guest addition after availability requests have been sent"""
        try:
            message_clean = message.strip()
            
            # Handle cancel
            if message_clean.lower() == 'cancel':
                event = planner.get_or_create_active_event()
                previous_stage = event.get_workflow_data('previous_stage_before_adding_guest', 'collecting_availability')
                
                planner.workflow_stage = previous_stage
                db.session.add(planner)
                db.session.commit()
                
                return f"""❌ Cancelled adding guest. Returned to {previous_stage.replace('_', ' ')}.

Type 'add guest' anytime to add more guests."""
            
            # Handle numbered contact selection
            if message_clean.isdigit():
                contact_number = int(message_clean)
                contacts = planner.contacts
                
                if 1 <= contact_number <= len(contacts):
                    selected_contact = contacts[contact_number - 1]
                    name = selected_contact.name
                    phone = selected_contact.phone_number
                else:
                    return f"""❌ Please choose from the available contacts (1-{len(contacts)}).

Or type 'cancel' to return."""
            else:
                # Try AI parsing first for flexible guest input
                name = None
                phone = None
                
                if self.ai_service.is_enabled():
                    ai_result = self.ai_service.parse_guest_input_with_ai(message_clean)
                    if ai_result and ai_result.get('success'):
                        name = ai_result.get('name', '').strip()
                        phone = ai_result.get('phone', '').strip()
                        logger.info(f"AI successfully parsed guest: name='{name}', phone='{phone}'")
                
                # Fallback to comma parsing if AI failed
                if not name or not phone:
                    if ',' not in message_clean:
                        return """Please enter guest details as: Name, Phone

Examples:
- Jane Smith, 555-123-4567
- mike - 5551234567
- Dr. Wilson: (555) 123-4567

Or type 'cancel' to return."""
                    
                    parts = [part.strip() for part in message_clean.split(',')]
                    if len(parts) != 2:
                        return """Please enter guest details as: Name, Phone

Examples:
- Jane Smith, 555-123-4567
- mike - 5551234567
- Dr. Wilson: (555) 123-4567

Or type 'cancel' to return."""
                    
                    name, phone = parts
            
            # Validate phone number
            from app.utils.phone import normalize_phone_number, validate_phone_number
            
            normalized_phone = normalize_phone_number(phone)
            if not validate_phone_number(normalized_phone):
                return f"""Invalid phone number: {phone}

Please enter a valid phone number.

Or type 'cancel' to return."""
            
            # Check for duplicates
            event = planner.get_or_create_active_event()
            existing_guest = Guest.query.filter_by(
                event_id=event.id,
                phone_number=normalized_phone
            ).first()
            
            if existing_guest:
                return f"""{name} ({phone}) is already invited to this event.

Add a different guest or type 'cancel' to return."""
            
            # Create new guest
            new_guest = Guest(
                event_id=event.id,
                name=name,
                phone_number=normalized_phone,
                availability_provided=False
            )
            db.session.add(new_guest)
            
            # Save as contact for future use
            existing_contact = Contact.query.filter_by(
                planner_id=planner.id,
                phone_number=normalized_phone
            ).first()
            
            if not existing_contact:
                new_contact = Contact(
                    planner_id=planner.id,
                    name=name,
                    phone_number=normalized_phone
                )
                db.session.add(new_contact)
            
            db.session.commit()
            
            # Send availability request to new guest
            from app.handlers.guest_availability_handler import GuestAvailabilityHandler
            from app.models import GuestState
            from app.services.sms_service import SMSService
            from datetime import datetime, timedelta
            
            # Create guest state for availability collection
            guest_state = GuestState.create_for_guest(
                phone_number=normalized_phone,
                event_id=event.id,
                state='awaiting_availability'
            )
            
            # Generate and send availability request
            guest_handler = GuestAvailabilityHandler()
            availability_message = guest_handler._send_availability_request(guest_state)
            
            # Send SMS to new guest
            sms_service = SMSService()
            sms_service.send_sms(normalized_phone, availability_message)
            
            # Return to previous stage
            previous_stage = event.get_workflow_data('previous_stage_before_adding_guest', 'collecting_availability')
            planner.workflow_stage = previous_stage
            db.session.add(planner)
            db.session.commit()
            
            logger.info(f"Added guest {name} and returned to {previous_stage}")
            
            return f"""✅ Added {name} to your event and sent availability request!

Returned to {previous_stage.replace('_', ' ')}. 
Type 'add guest' anytime to add more guests."""
            
        except Exception as e:
            logger.error(f"Error adding guest during availability: {e}")
            return "Sorry, something went wrong adding the guest. Please try again."
