from app import db
from app.models import Event, Planner
from app.services.overlap_service import OverlapService
import logging

logger = logging.getLogger(__name__)

class TimeSelectionHandler:
    """Handler for time selection from overlapping availability"""
    
    def handle_message(self, planner: Planner, message: str) -> str:
        """
        Handle planner messages during time selection.
        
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
            elif message_lower in ['back', 'go back']:
                return self._handle_back_command(planner, event)
            elif message_lower in ['refresh', 'update', 'check']:
                return self._show_overlaps(event)
            elif message_clean.isdigit():
                return self._handle_time_selection(planner, event, int(message_clean))
            else:
                return self._invalid_command_response()
                
        except Exception as e:
            logger.error(f"Error in time selection: {e}")
            return "Sorry, something went wrong. Please try again."
    
    def _show_overlaps(self, event: Event) -> str:
        """Show available time overlaps"""
        overlap_service = OverlapService()
        summary = overlap_service.get_overlaps_summary(event)
        
        total_guests = summary['total_guests']
        responded_guests = summary['responded_guests']
        overlaps = summary['all_overlaps']
        
        if responded_guests < total_guests:
            pending_count = total_guests - responded_guests
            return f"""⏳ Still waiting for {pending_count} guest{'s' if pending_count != 1 else ''} to respond.

📊 Current Status: {responded_guests}/{total_guests} guests responded

Commands:
- 'back' to return to availability tracking
- 'refresh' to check for new responses
- 'restart' to start over"""
        
        if not overlaps:
            # Transition to manual time selection when no overlaps found
            event.transition_to_stage('manual_time_selection')
            # Get planner and update their stage
            planner = event.planner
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
        
        # Show overlaps with ranking
        message = f"""🎯 Found {len(overlaps)} overlapping time{'s' if len(overlaps) != 1 else ''}!

📅 Available times (ranked by best fit):

"""
        
        for i, overlap in enumerate(overlaps[:10], 1):  # Show top 10
            time_slot = overlap.time_slot
            coverage = f"{overlap.guest_count}/{total_guests}"
            score = f"{overlap.score():.1f}"
            
            # Show who's available
            available_guests = ", ".join(time_slot.guests)
            
            message += f"""{i}. {time_slot.format_date_display()}
   ⏰ {time_slot.format_time_display()}
   👥 {coverage} guests ({overlap.coverage_percentage:.0f}%)
   🏆 Score: {score}
   ✅ Available: {available_guests}

"""
        
        message += """Reply with the number of your preferred time (e.g., '1', '2', '3').

Commands:
- 'back' to return to availability tracking
- 'refresh' to update overlaps"""
        
        return message
    
    def _handle_time_selection(self, planner: Planner, event: Event, selection: int) -> str:
        """Handle selection of a specific time slot"""
        overlap_service = OverlapService()
        overlaps = overlap_service.find_overlaps(event)
        
        if not overlaps:
            return """😔 No overlapping times available.

Reply 'back' to return to availability tracking."""
        
        if selection < 1 or selection > len(overlaps):
            return f"""❌ Invalid selection. Please choose a number between 1 and {len(overlaps)}.

Reply with the number of your preferred time."""
        
        # Get selected overlap
        selected_overlap = overlaps[selection - 1]
        time_slot = selected_overlap.time_slot
        
        # Store selection in event
        event.set_workflow_data('selected_time', {
            'date': time_slot.date.isoformat(),
            'start_time': time_slot.start_time.isoformat() if time_slot.start_time else None,
            'end_time': time_slot.end_time.isoformat() if time_slot.end_time else None,
            'all_day': time_slot.all_day,
            'available_guests': time_slot.guests,
            'guest_count': len(time_slot.guests),
            'total_guests': selected_overlap.total_guests,
            'score': selected_overlap.score()
        })
        
        # Transition to activity collection instead of final confirmation
        event.transition_to_stage('collecting_activity')
        planner.workflow_stage = 'collecting_activity'
        db.session.add(event)  # Make sure event changes are added
        db.session.add(planner)
        db.session.commit()
        
        logger.info(f"Event {event.id} time selected: {time_slot}")
        
        # Show time confirmation and activity prompt
        available_guests = ", ".join(time_slot.guests)
        coverage_pct = selected_overlap.coverage_percentage
        
        # Check if anyone is missing
        all_guests = [g.name for g in event.guests]
        missing_guests = [name for name in all_guests if name not in time_slot.guests]
        
        message = f"""✅ Perfect! You selected:

📅 {time_slot.format_date_display()}
⏰ {time_slot.format_time_display()}
👥 {len(time_slot.guests)}/{selected_overlap.total_guests} guests ({coverage_pct:.0f}%)

✅ Available: {available_guests}"""
        
        if missing_guests:
            message += f"""
❌ Not available: {", ".join(missing_guests)}"""
        
        message += """

Now for the activity:

🍕 Enter a venue/activity (e.g., Joe's Pizza, Hangout at Jude's)

🧠 Or text '1' for activity suggestions"""
        
        return message
    
    def _handle_back_command(self, planner: Planner, event: Event) -> str:
        """Handle going back to availability tracking"""
        # Transition back to availability collection
        event.transition_to_stage('collecting_availability')
        planner.workflow_stage = 'collecting_availability'
        db.session.add(planner)
        db.session.commit()
        
        # Show availability status
        from app.handlers.availability_tracking_handler import AvailabilityTrackingHandler
        handler = AvailabilityTrackingHandler()
        return handler._handle_view_responses(event)
    
    def _handle_restart_command(self, planner: Planner) -> str:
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
    
    def _invalid_command_response(self) -> str:
        """Response for invalid commands during time selection"""
        return """❌ I'm not sure what you mean.

Available commands:
- Reply with a number to select a time (e.g., '1', '2')
- 'back' to return to availability tracking
- 'refresh' to update available times
- 'restart' to start over"""
    
    def show_initial_overlaps(self, event: Event) -> str:
        """Show initial overlaps when entering time selection stage"""
        return self._show_overlaps(event)
