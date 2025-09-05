from app import db
from app.utils.date_formatter import DateTimeFormatter
import re
import logging

logger = logging.getLogger(__name__)

class ActivityCollectionHandler:
    """Handler for collecting event activity/venue type"""
    
    def handle_message(self, planner, message: str) -> str:
        """
        Handle activity collection from planners.
        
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
            
            # Handle "1" for activity suggestions 
            if message_clean == '1':
                return self._handle_activity_suggestions(event)
            
            # Check if this is a response to activity suggestions (after user typed "1")
            if event.get_workflow_data('awaiting_activity_details'):
                return self._handle_activity_details_response(event, message_clean)
            
            # Handle direct venue entry (user didn't type "1")
            return self._handle_direct_venue_entry(planner, event, message_clean)
            
        except Exception as e:
            logger.error(f"Error in activity collection: {e}")
            return "Sorry, something went wrong. Please try again."
    
    def _parse_activity(self, message: str) -> dict:
        """
        Parse activity and location from message.
        
        Args:
            message: Activity message
            
        Returns:
            dict: Activity info with 'activity' and optional 'location'
        """
        message_lower = message.lower().strip()
        
        # Check if message is too vague
        if message_lower in ['fun', 'something', 'anything', 'idk', 'whatever']:
            return None
        
        # Check if it's just a location
        location_only_patterns = ['manhattan', 'brooklyn', 'queens', 'bronx', 'downtown', 'uptown']
        if message_lower in location_only_patterns:
            return None
        
        # Check if it's just an activity without location
        activity_only_patterns = ['pizza', 'coffee', 'drinks', 'dinner', 'lunch', 'food']
        if message_lower in activity_only_patterns:
            return None
        
        # Parse "activity in location" format
        if ' in ' in message_lower:
            parts = message.split(' in ', 1)
            activity = parts[0].strip()
            location = parts[1].strip()
            
            # Validate both parts are meaningful
            if len(activity) > 2 and len(location) > 2:
                return {
                    'activity': activity,
                    'location': location
                }
        
        # Parse "location activity" format (e.g., "Manhattan pizza")
        location_activity_pattern = r'^(manhattan|brooklyn|queens|bronx|downtown|uptown)\s+(.+)$'
        match = re.match(location_activity_pattern, message_lower)
        if match:
            location = match.group(1)
            activity = match.group(2)
            return {
                'activity': activity,
                'location': location
            }
        
        # If it contains common activity keywords with descriptors, accept it
        activity_keywords = ['restaurant', 'bar', 'cafe', 'pizza', 'sushi', 'italian', 'chinese', 
                           'mexican', 'thai', 'indian', 'coffee', 'drinks', 'cocktails', 'beer',
                           'dinner', 'lunch', 'brunch', 'breakfast', 'food', 'eat', 'drink']
        
        location_keywords = ['manhattan', 'brooklyn', 'queens', 'bronx', 'nyc', 'new york',
                           'downtown', 'uptown', 'midtown', 'east', 'west', 'north', 'south',
                           'village', 'soho', 'tribeca', 'chinatown', 'lowereastside']
        
        has_activity = any(keyword in message_lower for keyword in activity_keywords)
        has_location = any(keyword in message_lower for keyword in location_keywords)
        
        if has_activity and has_location:
            return {'activity': message.strip()}
        elif has_activity and len(message.split()) >= 2:
            # Activity with descriptor but no explicit location
            return {'activity': message.strip(), 'location': 'New York'}
        
        # If message is descriptive enough (3+ words), accept it
        if len(message.split()) >= 3:
            return {'activity': message.strip(), 'location': 'New York'}
        
        return None
    
    def _handle_activity_suggestions(self, event):
        """Handle option "1" for activity suggestions"""
        # Mark that we're awaiting activity details for the suggestions path
        event.set_workflow_data('awaiting_activity_details', True)
        db.session.add(event)  # Ensure event is in session
        db.session.commit()
        
        return """What would you like to do and where?

Examples:
- 'Sushi in Williamsburg'
- 'Coffee in Tribeca'
- 'Bowling in Queens'"""
    
    def _get_event_from_context(self):
        """Helper to get event from current context - this is a workaround"""
        # This is a bit of a hack since we don't have planner in this method
        # In a real implementation, we'd restructure to pass the event
        # For now, we'll handle this in the main handle_message method
        return None
    
    def _handle_activity_details_response(self, event, message: str) -> str:
        """Handle response after user typed '1' and we asked for activity details"""
        # Parse the activity and location
        activity_info = self._parse_activity(message)
        
        if not activity_info:
            return self._invalid_activity_response()
        
        # Clear the awaiting flag
        event.set_workflow_data('awaiting_activity_details', False)
        
        # Save activity info
        event.set_workflow_data('activity', activity_info['activity'])
        event.set_workflow_data('location', activity_info.get('location', 'New York'))
        
        # Get venue suggestions
        from app.services.venue_service import VenueService
        venue_service = VenueService()
        venues = venue_service.get_venue_suggestions(
            activity_info['activity'], 
            activity_info.get('location', 'New York')
        )
        
        if venues:
            # Store suggestions and transition to venue selection
            event.set_workflow_data('venue_suggestions', venues)
            event.transition_to_stage('selecting_venue')
            event.planner.workflow_stage = 'selecting_venue'
            db.session.add(event.planner)
            db.session.commit()
            
            # Format and return venue suggestions
            formatted_message = venue_service.format_venue_suggestions(
                venues, activity_info['activity'], activity_info.get('location', 'New York')
            )
            
            logger.info(f"Event {event.id} showing venue suggestions for {activity_info}")
            return formatted_message
        else:
            # No suggestions available, ask for manual entry
            return f"""Sorry, I don't have suggestions for '{activity_info['activity']}' yet.

Please enter a specific venue name."""
    
    def _handle_direct_venue_entry(self, planner, event, message: str) -> str:
        """Handle direct venue entry (user didn't type '1')"""
        venue_name = message.strip()
        
        if not venue_name:
            return self._invalid_activity_response()
        
        # Store venue directly and go to final confirmation
        event.set_workflow_data('venue', venue_name)
        event.set_workflow_data('venue_description', 'Custom venue')
        
        # Transition to final confirmation
        event.transition_to_stage('final_confirmation')
        planner.workflow_stage = 'final_confirmation'
        db.session.add(planner)
        db.session.commit()
        
        logger.info(f"Event {event.id} direct venue entry: {venue_name}")
        
        return self._format_final_confirmation_with_venue(event, venue_name)
    
    def _format_final_confirmation_with_venue(self, event, venue_name: str) -> str:
        """Format final confirmation message with venue details"""
        # Get event details
        selected_time = event.get_workflow_data('selected_time', {})
        
        if selected_time:
            date_str = selected_time.get('date', '')
            start_time = selected_time.get('start_time', '')
            available_guests = selected_time.get('available_guests', [])
            guest_count = selected_time.get('guest_count', 0)
            total_guests = selected_time.get('total_guests', 0)
            
            # Format date and time using shorthand format
            try:
                date_obj = DateTimeFormatter.parse_date_from_string(date_str)
                start_time_obj = DateTimeFormatter.parse_time_from_string(start_time) if start_time else None
                
                if date_obj:
                    if start_time_obj:
                        datetime_display = DateTimeFormatter.format_datetime_short(date_obj, start_time_obj)
                    else:
                        datetime_display = DateTimeFormatter.format_date_short(date_obj)
                else:
                    datetime_display = "your selected time"
                    
            except (ValueError, TypeError):
                datetime_display = "your selected time"
        else:
            datetime_display = "your selected time"
            available_guests = []
            guest_count = 0
            total_guests = 0
        
        # Format guest list - always show all event guests
        event_guests = [g.name for g in event.guests]
        if event_guests:
            guest_list = ", ".join(event_guests)
            guest_summary = f"👥 {guest_list} ({len(event_guests)} guests)"
        else:
            guest_summary = "👥 Your guests"
        
        return f"""🎉 Your event is ready!

📅 {datetime_display}
📍 {venue_name}
{guest_summary}

What would you like to do?

1. Send invitations
2. Edit details
3. Pick different venue

Reply with 1, 2, or 3."""
    
    def _transition_to_final_confirmation(self, event):
        """Transition directly to final confirmation for Phase 2"""
        event.transition_to_stage('final_confirmation')
        db.session.commit()
        
        # Get event details
        dates_text = event.get_workflow_data('dates_text', 'your selected dates')
        activity = event.get_workflow_data('activity', 'your activity')
        
        # Get guest list
        guests = event.guests
        guest_names = [g.name for g in guests]
        
        if len(guest_names) == 0:
            attendees = "No guests"
        elif len(guest_names) == 1:
            attendees = guest_names[0]
        else:
            attendees = ', '.join(guest_names[:-1]) + f" and {guest_names[-1]}"
        
        return f"""🎉 Event Ready to Send!

📅 Date: {dates_text}
🎯 Activity: {activity}
👥 Attendees: {attendees}

Would you like to:
1. Send invitations to guests
2. Edit details (date/activity/guests)

Or reply 'restart' to start over with a new event"""
    
    def _invalid_activity_response(self):
        """Response for invalid activity input"""
        return """❌ Please be more specific about the activity.

Examples:
- 'Drinks in west village'
- 'Italian dinner in Manhattan'
- 'Coffee and catch up in Brooklyn'

Try again:"""
    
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
