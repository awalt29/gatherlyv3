from app import db
from app.services.venue_service import VenueService
from app.utils.date_formatter import DateTimeFormatter
import logging

logger = logging.getLogger(__name__)

class VenueSelectionHandler:
    """Handler for venue selection from curated suggestions"""
    
    def handle_message(self, planner, message: str) -> str:
        """
        Handle venue selection messages.
        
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
            
            # Handle back command (return to activity collection)
            if message_lower in ['back', 'go back']:
                return self._handle_back_command(planner, event)
            
            # Handle new list command (regenerate suggestions)
            if message_lower in ['new list', 'more options', 'different']:
                return self._handle_new_list_command(event)
            
            # Get stored venue suggestions from event
            venue_suggestions = event.get_workflow_data('venue_suggestions', [])
            
            # Handle numbered selection (1, 2, 3)
            if message_clean.isdigit():
                return self._handle_numbered_selection(planner, event, int(message_clean), venue_suggestions)
            
            # Handle manual venue entry (anything else)
            return self._handle_manual_venue_entry(planner, event, message_clean)
                
        except Exception as e:
            logger.error(f"Error in venue selection: {e}")
            return "Sorry, something went wrong. Please try again."
    
    def _handle_numbered_selection(self, planner, event, selection: int, venue_suggestions: list) -> str:
        """Handle numbered venue selection (1, 2, 3, 4, 5)"""
        venue_service = VenueService()
        
        # Handle option 4: Generate a new list
        if selection == 4:
            return self._handle_new_list_command(event)
        
        # Handle option 5: Select a new activity
        if selection == 5:
            return self._handle_back_command(planner, event)
        
        # Handle venue selection (1, 2, 3)
        selected_venue = venue_service.get_venue_by_selection(venue_suggestions, selection)
        
        if not selected_venue:
            return f"""❌ Please choose from the available options (1,2,3,4, or 5).

Select an option (1,2,3) or select:
4. Generate a new list
5. Select a new activity"""
        
        # Store selected venue
        event.set_workflow_data('venue', selected_venue['name'])
        event.set_workflow_data('venue_link', selected_venue['link'])
        event.set_workflow_data('venue_description', selected_venue['description'])
        
        # Transition to final confirmation
        event.transition_to_stage('final_confirmation')
        planner.workflow_stage = 'final_confirmation'
        db.session.add(event)
        db.session.add(planner)
        db.session.commit()
        
        logger.info(f"Event {event.id} venue selected: {selected_venue['name']}")
        
        return self._format_final_confirmation(event, selected_venue)
    
    def _handle_manual_venue_entry(self, planner, event, venue_name: str) -> str:
        """Handle manual venue entry"""
        if not venue_name:
            return """Please enter a venue name or select 1, 2, or 3."""
        
        # Store manual venue (no link since it's not from our curated list)
        event.set_workflow_data('venue', venue_name)
        event.set_workflow_data('venue_link', self._generate_manual_venue_link(venue_name, event))
        event.set_workflow_data('venue_description', 'Custom venue')
        
        # Transition to final confirmation
        event.transition_to_stage('final_confirmation')
        planner.workflow_stage = 'final_confirmation'
        db.session.add(event)
        db.session.add(planner)
        db.session.commit()
        
        logger.info(f"Event {event.id} manual venue entered: {venue_name}")
        
        return self._format_final_confirmation_manual(event, venue_name)
    
    def _handle_back_command(self, planner, event) -> str:
        """Handle going back to activity collection"""
        # Clear venue suggestions and return to activity collection
        event.set_workflow_data('venue_suggestions', [])
        event.transition_to_stage('collecting_activity')
        planner.workflow_stage = 'collecting_activity'
        db.session.add(event)
        db.session.add(planner)
        db.session.commit()
        
        return """What activity are you planning?

Examples:
- "Sushi in Williamsburg"
- "Coffee in Tribeca"
- "Bowling in Queens"

or enter a specific venue name."""
    
    def _handle_new_list_command(self, event) -> str:
        """Handle request for new venue suggestions"""
        # Get original activity info
        activity = event.get_workflow_data('activity', '')
        location = event.get_workflow_data('location', 'New York')
        
        if not activity:
            return """I need to know what activity you're looking for first.

Please go back and specify an activity (e.g., "sushi in williamsburg")."""
        
        # Generate new suggestions excluding previous ones
        venue_service = VenueService()
        previous_venues = event.get_workflow_data('venue_suggestions', [])
        venues = venue_service.get_venue_suggestions(
            activity, location, 
            exclude_previous=True, 
            previous_venues=previous_venues
        )
        
        if not venues:
            return f"""Sorry, I don't have more suggestions for '{activity}' yet.

Please enter a specific venue name."""
        
        # Store suggestions in event
        event.set_workflow_data('venue_suggestions', venues)
        db.session.commit()
        
        # Get emoji for activity
        emoji = venues[0].get('emoji', '📍') if venues else '🔄'
        
        # Add regeneration header
        regen_header = f"🔄 Let me find different options for {activity}"
        if location and location.lower() not in ['new york', 'ny', '']:
            regen_header += f" in {location.lower()}"
        regen_header += "...\n\n"
        
        # Format suggestions
        formatted_message = venue_service.format_venue_suggestions(venues, activity, location)
        
        # Replace the "Perfect!" header with regeneration header
        if formatted_message.startswith(emoji):
            # Find the end of the first line and replace it
            first_line_end = formatted_message.find('\n')
            if first_line_end != -1:
                formatted_message = regen_header + formatted_message[first_line_end+1:]
        
        return formatted_message
    
    def _handle_restart_command(self, planner) -> str:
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
    
    def _generate_manual_venue_link(self, venue_name: str, event) -> str:
        """Generate Google Maps link for manually entered venue"""
        location = event.get_workflow_data('location', 'New York')
        search_query = f"{venue_name} {location}".replace(' ', '+')
        return f"https://www.google.com/maps/search/{search_query}"
    
    def _format_final_confirmation(self, event, selected_venue: dict) -> str:
        """Format final confirmation with selected venue"""
        # Refresh event to ensure we have latest data
        db.session.refresh(event)
        
        # Try to get time from overlap selection first
        selected_time = event.get_workflow_data('selected_time', {})
        
        if selected_time:
            # Time selection from overlaps or manual datetime
            date_str = selected_time.get('date', '')
            start_time = selected_time.get('start_time', '') or selected_time.get('time', '')
            end_time = selected_time.get('end_time', '')
            available_guests = selected_time.get('available_guests', [])
            guest_count = selected_time.get('guest_count', 0)
            total_guests = selected_time.get('total_guests', 0)
            
            # Check if this is a manual datetime entry (has display_text)
            if selected_time.get('display_text'):
                datetime_display = selected_time.get('display_text')
            else:
                # Format date and time for overlap selection using shorthand format
                try:
                    date_obj = DateTimeFormatter.parse_date_from_string(date_str)
                    start_time_obj = DateTimeFormatter.parse_time_from_string(start_time) if start_time else None
                    end_time_obj = DateTimeFormatter.parse_time_from_string(end_time) if end_time else None
                    
                    if date_obj:
                        if start_time_obj and end_time_obj:
                            datetime_display = DateTimeFormatter.format_datetime_short(date_obj, start_time_obj, end_time_obj)
                        elif start_time_obj:
                            datetime_display = DateTimeFormatter.format_datetime_short(date_obj, start_time_obj)
                        else:
                            datetime_display = DateTimeFormatter.format_date_short(date_obj)
                    else:
                        datetime_display = "your selected time"
                        
                except (ValueError, TypeError) as e:
                    logger.error(f"Error formatting overlap time display: {e}")
                    datetime_display = "your selected time"
        else:
            # Manual time selection - get from dates_text
            datetime_display = event.get_workflow_data('dates_text', 'your selected time')
            available_guests = []
            guest_count = 0
            total_guests = 0
        
        # Format guest list
        if available_guests:
            guest_list = ", ".join(available_guests)
            guest_summary = f"👥 {guest_list} ({guest_count}/{total_guests} guests)"
        else:
            # Manual time selection - get all guests from event
            all_guests = [g.name for g in event.guests]
            if all_guests:
                guest_list = ", ".join(all_guests)
                guest_summary = f"👥 {guest_list}"
            else:
                guest_summary = "👥 Your guests"
        
        return f"""🎉 Your event is ready!

📅 {datetime_display}
{selected_venue['emoji']} {selected_venue['name']}
💬 {selected_venue['description']}
📍 {selected_venue['link']}
{guest_summary}

What would you like to do?

1. Send invitations
2. Edit details
3. Pick different venue

Reply with 1, 2, or 3."""
    
    def _format_final_confirmation_manual(self, event, venue_name: str) -> str:
        """Format final confirmation with manually entered venue"""
        # Refresh event to ensure we have latest data
        db.session.refresh(event)
        
        # Get event details
        selected_time = event.get_workflow_data('selected_time', {})
        
        if selected_time:
            # Time selection from overlaps or manual datetime
            date_str = selected_time.get('date', '')
            start_time = selected_time.get('start_time', '') or selected_time.get('time', '')
            end_time = selected_time.get('end_time', '')
            available_guests = selected_time.get('available_guests', [])
            guest_count = selected_time.get('guest_count', 0)
            total_guests = selected_time.get('total_guests', 0)
            
            # Check if this is a manual datetime entry (has display_text)
            if selected_time.get('display_text'):
                datetime_display = selected_time.get('display_text')
            else:
                # Format date and time for overlap selection
                try:
                    date_obj = DateTimeFormatter.parse_date_from_string(date_str)
                    start_time_obj = DateTimeFormatter.parse_time_from_string(start_time) if start_time else None
                    end_time_obj = DateTimeFormatter.parse_time_from_string(end_time) if end_time else None
                    
                    if date_obj:
                        if start_time_obj and end_time_obj:
                            datetime_display = DateTimeFormatter.format_datetime_short(date_obj, start_time_obj, end_time_obj)
                        elif start_time_obj:
                            datetime_display = DateTimeFormatter.format_datetime_short(date_obj, start_time_obj)
                        else:
                            datetime_display = DateTimeFormatter.format_date_short(date_obj)
                    else:
                        datetime_display = "your selected time"
                        
                except (ValueError, TypeError) as e:
                    logger.error(f"Error formatting overlap time display in manual method: {e}")
                    datetime_display = "your selected time"
        else:
            # Manual time selection - get from dates_text
            datetime_display = event.get_workflow_data('dates_text', 'your selected time')
            available_guests = []
            guest_count = 0
            total_guests = 0
        
        # Format guest list
        if available_guests:
            # From overlap data
            guest_list = ", ".join(available_guests)
            guest_summary = f"👥 {guest_list} ({guest_count}/{total_guests} guests)"
        else:
            # Manual time selection - get all guests from event
            all_guests = [g.name for g in event.guests]
            if all_guests:
                guest_list = ", ".join(all_guests)
                guest_summary = f"👥 {guest_list}"
            else:
                guest_summary = "👥 Your guests"
        
        # Get venue link
        venue_link = event.get_workflow_data('venue_link', '')
        
        return f"""🎉 Your event is ready!

📅 {datetime_display}
📍 {venue_name}
🔗 {venue_link}
{guest_summary}

What would you like to do?

1. Send invitations
2. Edit details
3. Pick different venue

Reply with 1, 2, or 3."""
