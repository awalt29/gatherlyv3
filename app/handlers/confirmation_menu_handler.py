from app import db
import logging

logger = logging.getLogger(__name__)

class ConfirmationMenuHandler:
    """Handler for the 3-option confirmation menu"""
    
    def handle_message(self, planner, message: str) -> str:
        """
        Handle confirmation menu choices.
        
        Args:
            planner: Planner model instance
            message: User's message
            
        Returns:
            str: Response message
        """
        try:
            message_clean = message.strip()
            message_lower = message_clean.lower()
            
            # Get active event
            event = planner.get_or_create_active_event()
            
            # Handle restart command
            if message_lower == 'restart':
                return self._handle_restart_command(planner)
            
            # Handle menu options
            if message_clean == '1':
                return self._handle_request_availability(event)
            elif message_clean == '2':
                return self._handle_change_dates(event)
            elif message_clean == '3':
                return self._handle_add_guests(event, planner)
            else:
                return self._invalid_option_response(event)
                
        except Exception as e:
            logger.error(f"Error in confirmation menu: {e}")
            return "Sorry, something went wrong. Please try again."
    
    def _handle_request_availability(self, event):
        """Handle option 1: Request guest availability"""
        from app.models import GuestState
        from app.services.sms_service import SMSService
        from app.handlers.guest_availability_handler import GuestAvailabilityHandler
        
        guests = event.guests
        if not guests:
            return "❌ You need to add guests first. Please go back and add guests."
        
        # Create guest states and send availability requests
        sms_service = SMSService()
        guest_handler = GuestAvailabilityHandler()
        sent_count = 0
        
        for guest in guests:
            try:
                # Create guest state for availability collection
                guest_state = GuestState.create_for_guest(
                    phone_number=guest.phone_number,
                    event_id=event.id,
                    state='awaiting_availability'
                )
                
                # Generate availability request message
                request_message = guest_handler._send_availability_request(guest_state)
                
                # Send SMS to guest
                if sms_service.send_sms(guest.phone_number, request_message):
                    sent_count += 1
                    logger.info(f"Sent availability request to {guest.name} ({guest.phone_number})")
                else:
                    logger.error(f"Failed to send SMS to {guest.name} ({guest.phone_number})")
                    # Clean up guest state if SMS failed
                    guest_state.delete()
                    
            except Exception as e:
                logger.error(f"Error sending availability request to {guest.name}: {e}")
        
        # Transition to availability collection stage
        event.transition_to_stage('collecting_availability')
        event.planner.workflow_stage = 'collecting_availability'
        db.session.add(event.planner)
        db.session.commit()
        
        logger.info(f"Event {event.id} transitioned to availability collection, sent {sent_count} requests")
        
        if sent_count > 0:
            return f"""💌 Availability requests sent to {sent_count} guest{'s' if sent_count != 1 else ''}!

🔔 You'll get notified as they respond.

Commands:
- 'Add Guests' to add more guests
- 'Remind' to send follow-ups"""
        else:
            return """❌ Failed to send availability requests. Please check your Twilio configuration or try again later.

You can continue planning and send requests later."""
    
    def _handle_change_dates(self, event):
        """Handle option 2: Change the dates"""
        # Transition back to date collection
        event.transition_to_stage('collecting_dates')
        event.planner.workflow_stage = 'collecting_dates'
        db.session.add(event.planner)
        db.session.commit()
        
        return """What dates are you thinking for your event?

You can say things like:
- 'Saturday and Sunday'
- '7/12,7/13,7/14'
- '8/5-8/12'"""
    
    def _handle_add_guests(self, event, planner):
        """Handle option 3: Add more guests"""
        # Transition back to guest collection
        event.transition_to_stage('collecting_guests')
        event.planner.workflow_stage = 'collecting_guests'
        db.session.add(event.planner)
        db.session.commit()
        
        # Show contact list
        contacts = planner.contacts
        if contacts:
            contact_list = ""
            for i, contact in enumerate(contacts, 1):
                contact_list += f"{i}. {contact.name} ({contact.phone_number})\n"
            
            return f"""Who else is coming?

Contacts:
{contact_list}
Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

💡 Commands:
- 'Remove contact'
- 'Restart'"""
        else:
            return """Who else is coming?

Add guests as: Name, Phone
(E.g., John Doe, 123-456-7890)

Add one guest at a time.

💡 Commands:
- 'Remove contact'
- 'Restart'"""
    
    def _invalid_option_response(self, event):
        """Response for invalid menu option"""
        dates_text = event.get_workflow_data('dates_text', 'your selected dates')
        
        # Get guest list
        guests = event.guests
        guest_names = [g.name for g in guests]
        
        if len(guest_names) == 0:
            guest_list = "No guests added yet"
        elif len(guest_names) == 1:
            guest_list = guest_names[0]
        else:
            guest_list = ', '.join(guest_names[:-1]) + f" and {guest_names[-1]}"
        
        return f"""❌ Please reply with 1, 2, or 3 to choose an option.

Planning for: {dates_text}
Guest list: {guest_list}

Would you like to:
1. Request guest availability
2. Change the dates
3. Add more guests

Reply with 1, 2, or 3."""
    
    def _handle_restart_command(self, planner):
        """Handle restart command"""
        # Reset to guest collection
        planner.workflow_stage = 'collecting_guests'
        db.session.commit()
        
        contacts = planner.contacts
        if contacts:
            contact_list = ""
            for i, contact in enumerate(contacts, 1):
                contact_list += f"{i}. {contact.name} ({contact.phone_number})\n"
            
            return f"""Let's plan your event!

Who's coming?

Contacts:
{contact_list}
Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890')."""
        else:
            return """Let's plan your event!

Who's coming?

Add guests as: Name, Phone
(E.g., John Doe, 123-456-7890)

Add one guest at a time."""
