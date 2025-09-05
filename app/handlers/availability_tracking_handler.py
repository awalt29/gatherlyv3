from app import db
from app.models import GuestState, Availability
import logging

logger = logging.getLogger(__name__)

class AvailabilityTrackingHandler:
    """Handler for tracking guest availability responses"""
    
    def handle_message(self, planner, message: str) -> str:
        """
        Handle planner messages during availability collection.
        
        Args:
            planner: Planner model instance
            message: Planner's message
            
        Returns:
            str: Response message
        """
        try:
            message_clean = message.strip()
            message_lower = message_clean.lower()
            
            # Get active event
            event = planner.get_or_create_active_event()
            
            # Handle commands
            if message_lower == 'restart':
                return self._handle_restart_command(planner)
            elif message_lower in ['add guest', 'add guests']:
                return self._handle_add_guest_command(planner, event)
            elif message_clean == '1':
                # Check if this is "view responses" or "pick a time"
                # If we already showed responses, this means "pick a time"
                return self._handle_pick_time_command(planner, event)
            elif message_lower == 'remind':
                return self._handle_remind_command(event)
            else:
                return self._invalid_command_response()
                
        except Exception as e:
            logger.error(f"Error in availability tracking: {e}")
            return "Sorry, something went wrong. Please try again."
    
    def _handle_view_responses(self, event):
        """Handle '1' command to view current responses"""
        guests = event.guests
        total_guests = len(guests)
        responded_guests = [g for g in guests if g.availability_provided]
        pending_guests = [g for g in guests if not g.availability_provided]
        
        response_count = len(responded_guests)
        pending_count = len(pending_guests)
        
        if response_count == 0:
            return f"""📊 Availability Status:

✅ Responded: 0/{total_guests}
⏳ Pending: {pending_count}

Still waiting for:
{chr(10).join([f'- {g.name}' for g in pending_guests])}

Send 'remind' to send follow-up messages or 'add guests' to invite more people."""
        
        # Show response summary
        message = f"""📊 Availability Status:

✅ Responded: {response_count}/{total_guests}
⏳ Pending: {pending_count}"""
        
        if pending_count > 0:
            message += f"""

Still waiting for:
{chr(10).join([f'- {g.name}' for g in pending_guests])}

Commands:
- 'remind' to send follow-up messages
- 'add guests' to invite more people
- '1' to pick a time with current responses"""
        else:
            message += """

🎉 Everyone has responded!

Commands:
- '1' to pick a time from overlaps
- 'add guests' to invite more people"""
        
        return message
    
    def _handle_remind_command(self, event):
        """Handle 'remind' command to send follow-up messages"""
        from app.services.sms_service import SMSService
        from app.handlers.guest_availability_handler import GuestAvailabilityHandler
        
        # Find pending guests with active guest states
        pending_guests = []
        for guest in event.guests:
            if not guest.availability_provided:
                guest_state = GuestState.find_active_state(guest.phone_number)
                if guest_state:
                    pending_guests.append((guest, guest_state))
        
        if not pending_guests:
            return """📊 No pending responses to remind.

All guests have either responded or don't have active invitation states."""
        
        # Send reminders
        sms_service = SMSService()
        guest_handler = GuestAvailabilityHandler()
        reminded_count = 0
        
        for guest, guest_state in pending_guests:
            try:
                # Generate simple reminder message (not the full availability request)
                event = guest_state.event
                
                reminder_message = f"""⏰ Friendly Reminder

{event.planner.name} wants to hang out and is awaiting your response!"""
                
                # Send SMS reminder
                if sms_service.send_sms(guest.phone_number, reminder_message):
                    reminded_count += 1
                    logger.info(f"Sent reminder to {guest.name} ({guest.phone_number})")
                else:
                    logger.error(f"Failed to send reminder to {guest.name} ({guest.phone_number})")
                    
            except Exception as e:
                logger.error(f"Error sending reminder to {guest.name}: {e}")
        
        if reminded_count > 0:
            pending_names = [guest.name for guest, _ in pending_guests]
            
            return f"""📨 Reminder messages sent to {reminded_count} guest{'s' if reminded_count != 1 else ''}!

Still waiting for:
{chr(10).join([f'- {name}' for name in pending_names])}

Send '1' to view current responses or 'add guests' to invite more people."""
        else:
            return """❌ Failed to send reminder messages. Please check your Twilio configuration or try again later."""
    
    def _handle_pick_time_command(self, planner, event):
        """Handle '1' command to pick a time from overlaps"""
        # Check if we have any responses
        responded_guests = [g for g in event.guests if g.availability_provided]
        
        if len(responded_guests) < 2:
            # Transition to manual time selection (but continue forward in flow)
            event.transition_to_stage('manual_time_selection')
            planner.workflow_stage = 'manual_time_selection'
            db.session.add(planner)
            db.session.commit()
            
            return """😔 No overlapping times found. Not a problem! You have options:

Set a time:
- 'Friday at 7pm'
- 'September 7th at 6pm' 
- 'Tomorrow at 8pm'

Or use these commands:
- 'remind' to send reminders
- 'restart' to start over

💡 Tip: If more guests respond, you'll automatically see updated overlaps!"""
        
        # Transition to time selection stage
        event.transition_to_stage('selecting_time')
        planner.workflow_stage = 'selecting_time'
        db.session.add(planner)
        db.session.commit()
        
        # Show initial overlaps
        from app.handlers.time_selection_handler import TimeSelectionHandler
        handler = TimeSelectionHandler()
        return handler.show_initial_overlaps(event)
    
    def _handle_add_guest_command(self, planner, event):
        """Handle 'add guest' command during availability collection"""
        # Store current stage and transition to guest collection
        event.set_workflow_data('previous_stage', 'collecting_availability')
        event.transition_to_stage('collecting_guests')
        planner.workflow_stage = 'collecting_guests'
        db.session.add(planner)
        db.session.commit()
        
        # Show contact list for adding guests
        contacts = planner.contacts
        if contacts:
            contact_list = ""
            for i, contact in enumerate(contacts, 1):
                contact_list += f"{i}. {contact.name} ({contact.phone_number})\n"
            
            return f"""Who would you like to add?

Contacts:
{contact_list}
Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

Add one guest at a time."""
        else:
            return """Who would you like to add?

Add guests as: Name, Phone
(E.g., John Doe, 123-456-7890)

Add one guest at a time."""
    
    def _handle_restart_command(self, planner):
        """Handle restart command"""
        # Reset to guest collection
        planner.workflow_stage = 'collecting_guests'
        db.session.add(planner)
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
    
    def _invalid_command_response(self):
        """Response for invalid commands during availability collection"""
        return """❌ I'm not sure what you mean.

Available commands:
- '1' to view availability status
- 'add guests' to invite more people
- 'remind' to nudge pending guests
- 'restart' to start over"""
