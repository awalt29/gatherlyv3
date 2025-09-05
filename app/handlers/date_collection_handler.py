from app import db
from app.services.ai_service import AIService
from datetime import datetime, timedelta
import re
import logging

logger = logging.getLogger(__name__)

class DateCollectionHandler:
    """Handler for collecting event dates with AI-enhanced parsing"""
    
    def __init__(self):
        """Initialize with AI service"""
        self.ai_service = AIService()
    
    def handle_message(self, planner, message: str) -> str:
        """
        Handle date collection from planners.
        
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
            
            # Handle commands specific to manual time selection
            if planner.workflow_stage == 'manual_time_selection':
                if message_clean == '1':
                    # User wants to go back and view current overlaps instead
                    return self._handle_view_overlaps_command(planner, event)
            
            # Parse dates using AI first, then fallback to simple parsing
            parsed_dates = self._parse_date_input(message_clean)
            
            if not parsed_dates:
                return self._invalid_date_response()
            
            # Validate dates are in the future
            today = datetime.now().date()
            future_dates = []
            for date_str in parsed_dates:
                try:
                    date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
                    if date_obj >= today:
                        future_dates.append(date_str)
                except ValueError:
                    continue
            
            if not future_dates:
                return """❌ Those dates are in the past. Please choose future dates.

Examples:
- 'Next Friday and Saturday'
- 'December 15-17'
- '8/1, 8/3, 8/5'

Try again:"""
            
            if len(future_dates) > 4:
                return """❌ That's a lot of dates! Please choose 1-4 dates to make coordination easier.

Examples:
- 'Friday and Saturday'
- 'December 15-17'

Try again:"""
            
            # Save dates and transition
            event.set_workflow_data('dates', future_dates)
            event.set_workflow_data('dates_text', self._format_dates_display(future_dates))
            
            # Check if this is manual time selection (no overlap scenario)
            if planner.workflow_stage == 'manual_time_selection':
                # For manual time selection, we need to parse both date AND time
                from app.services.ai_service import AIService
                ai_service = AIService()
                
                # Try to parse as date-time combination
                datetime_result = ai_service.parse_datetime_with_ai(message)
                
                if datetime_result and datetime_result.get('success'):
                    # Store the complete datetime information
                    selected_datetime = {
                        'date': datetime_result['date'],
                        'all_day': datetime_result.get('all_day', False),
                        'display_text': datetime_result.get('display_text', message)
                    }
                    
                    if not datetime_result.get('all_day'):
                        selected_datetime['time'] = datetime_result.get('time', '')
                    
                    # Store as selected_time (similar to overlap selection)
                    event.set_workflow_data('selected_time', selected_datetime)
                    event.set_workflow_data('dates_text', datetime_result.get('display_text', message))
                    
                    logger.info(f"Event {event.id} manual datetime set: {selected_datetime}")
                    logger.info(f"Event {event.id} stored selected_time: {event.get_workflow_data('selected_time')}")
                else:
                    # Fallback to date-only parsing
                    event.set_workflow_data('dates_text', self._format_dates_display(future_dates))
                    logger.info(f"Event {event.id} manual date set (no time): {future_dates}")
                
                # Continue forward to activity collection
                event.transition_to_stage('collecting_activity')
                planner.workflow_stage = 'collecting_activity'
                
                # Commit all changes together
                db.session.add(event)
                db.session.add(planner)
                db.session.commit()
                
                # Show activity collection prompt with proper formatting
                dates_text = event.get_workflow_data('dates_text', 'your selected time')
                return f"""✅ Perfect! Time selected: {dates_text}

Now for the activity:

🍕 Enter a venue/activity (e.g., Joe's Pizza, Hangout at Jude's)

🧠 Or text '1' for activity suggestions"""
            else:
                # Normal flow - go to confirmation
                event.transition_to_stage('awaiting_confirmation')
                planner.workflow_stage = 'awaiting_confirmation'
                db.session.add(planner)
                db.session.commit()
                
                logger.info(f"Event {event.id} dates set to: {future_dates}")
                
                return self._show_confirmation_menu(event)
            
        except Exception as e:
            logger.error(f"Error in date collection: {e}")
            return "Sorry, something went wrong. Please try again."
    
    def _parse_date_input(self, text: str) -> list:
        """
        Parse date input using AI first, then fallback to regex.
        
        Args:
            text: Input text containing dates
            
        Returns:
            List of date strings in YYYY-MM-DD format
        """
        # Try AI parsing first
        if self.ai_service.is_enabled():
            ai_result = self.ai_service.parse_dates_with_ai(text)
            logger.info(f"AI date parsing result for '{text}': {ai_result}")
            if ai_result and ai_result.get('success'):
                dates = ai_result.get('dates', [])
                if dates:
                    logger.info(f"AI successfully parsed dates: {dates}")
                    return dates
        
        # Fallback to simple regex parsing
        logger.debug("Using regex fallback for date parsing")
        return self._simple_parse_dates(text)
    
    def _simple_parse_dates(self, text: str) -> list:
        """
        Simple date parsing without AI - handles common patterns.
        
        Args:
            text: Date text to parse
            
        Returns:
            list: List of date strings in YYYY-MM-DD format
        """
        text_lower = text.lower().strip()
        today = datetime.now()
        dates = []
        
        # Handle "Friday and Saturday" combinations
        if 'friday' in text_lower and 'saturday' in text_lower:
            next_friday = self._get_next_weekday(today, 4)  # Friday = 4
            next_saturday = next_friday + timedelta(days=1)
            return [next_friday.strftime('%Y-%m-%d'), next_saturday.strftime('%Y-%m-%d')]
        
        if 'saturday' in text_lower and 'sunday' in text_lower:
            next_saturday = self._get_next_weekday(today, 5)  # Saturday = 5
            next_sunday = next_saturday + timedelta(days=1)
            return [next_saturday.strftime('%Y-%m-%d'), next_sunday.strftime('%Y-%m-%d')]
        
        # Handle single weekdays
        weekdays = {
            'monday': 0, 'tuesday': 1, 'wednesday': 2, 'thursday': 3,
            'friday': 4, 'saturday': 5, 'sunday': 6
        }
        
        for day_name, day_num in weekdays.items():
            if day_name in text_lower:
                next_day = self._get_next_weekday(today, day_num)
                dates.append(next_day.strftime('%Y-%m-%d'))
        
        # Handle "next Friday" patterns
        if 'next' in text_lower:
            for day_name, day_num in weekdays.items():
                if day_name in text_lower:
                    next_day = self._get_next_weekday(today, day_num)
                    # If it's "next", add a week
                    next_day = next_day + timedelta(days=7)
                    dates.append(next_day.strftime('%Y-%m-%d'))
        
        # Handle date ranges like "15-17" or "December 15-17"
        date_range_pattern = r'(\w+\s+)?(\d{1,2})-(\d{1,2})'
        match = re.search(date_range_pattern, text)
        if match:
            month_text = match.group(1)
            start_day = int(match.group(2))
            end_day = int(match.group(3))
            
            # Default to current month if no month specified
            if month_text:
                month_num = self._parse_month(month_text.strip())
            else:
                month_num = today.month
            
            if month_num and start_day <= end_day:
                year = today.year
                # If month is in the past, use next year
                if month_num < today.month:
                    year += 1
                
                for day in range(start_day, end_day + 1):
                    try:
                        date_obj = datetime(year, month_num, day)
                        dates.append(date_obj.strftime('%Y-%m-%d'))
                    except ValueError:
                        continue
        
        # Handle specific date formats like "8/1, 8/3, 8/5"
        date_list_pattern = r'(\d{1,2})/(\d{1,2})'
        matches = re.findall(date_list_pattern, text)
        if matches:
            year = today.year
            for month_str, day_str in matches:
                try:
                    month = int(month_str)
                    day = int(day_str)
                    # If month is in the past, use next year
                    if month < today.month:
                        year = today.year + 1
                    date_obj = datetime(year, month, day)
                    dates.append(date_obj.strftime('%Y-%m-%d'))
                except ValueError:
                    continue
        
        return dates
    
    def _get_next_weekday(self, from_date: datetime, weekday: int) -> datetime:
        """Get the next occurrence of a weekday"""
        days_ahead = weekday - from_date.weekday()
        if days_ahead <= 0:  # Target day already happened this week
            days_ahead += 7
        return from_date + timedelta(days_ahead)
    
    def _parse_month(self, month_text: str) -> int:
        """Parse month name to number"""
        months = {
            'january': 1, 'february': 2, 'march': 3, 'april': 4,
            'may': 5, 'june': 6, 'july': 7, 'august': 8,
            'september': 9, 'october': 10, 'november': 11, 'december': 12,
            'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
            'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12
        }
        return months.get(month_text.lower())
    
    def _format_dates_display(self, date_strings: list) -> str:
        """Format dates for display - matches requirements format"""
        formatted_dates = []
        for date_str in date_strings:
            try:
                date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                # Use %-d to remove leading zero from day
                formatted = date_obj.strftime('%A, %B %-d')
                formatted_dates.append(formatted)
            except ValueError:
                formatted_dates.append(date_str)
        
        if len(formatted_dates) == 1:
            return formatted_dates[0]
        elif len(formatted_dates) == 2:
            return f"{formatted_dates[0]} and {formatted_dates[1]}"
        else:
            return ', '.join(formatted_dates[:-1]) + f" and {formatted_dates[-1]}"
    
    def _show_confirmation_menu(self, event) -> str:
        """Show the 3-option confirmation menu"""
        dates_text = event.get_workflow_data('dates_text', 'your selected dates')
        
        # Get guest list - format each guest on separate line with phone number
        guests = event.guests
        
        if len(guests) == 0:
            guest_list = "- No guests added yet"
        else:
            guest_lines = []
            for guest in guests:
                guest_lines.append(f"- {guest.name} ({guest.phone_number})")
            guest_list = "\n".join(guest_lines)
        
        # Format dates as list items (each date on separate line with dash)
        dates = event.get_workflow_data('dates', [])
        if dates:
            date_lines = []
            for date_str in dates:
                try:
                    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                    formatted_date = date_obj.strftime('%A, %B %-d')
                    date_lines.append(f"- {formatted_date}")
                except ValueError:
                    date_lines.append(f"- {date_str}")
            dates_list = "\n".join(date_lines)
        else:
            dates_list = "- No dates selected"
        
        return f"""Got it, planning for:
{dates_list}

Guest list:
{guest_list}

Would you like to:
1. Request guest availability
2. Change the dates
3. Add more guests

Reply with 1, 2, or 3."""
    
    def _invalid_date_response(self) -> str:
        """Response for invalid date input"""
        return """❌ I couldn't understand those dates. Please be more specific.

Examples:
- 'Saturday and Sunday'
- 'December 15-17'
- '8/1, 8/3, 8/5'
- 'Next Friday and Saturday'

Try again:"""
    
    def _handle_restart_command(self, planner):
        """Handle restart command"""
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
    
    def _handle_view_overlaps_command(self, planner, event):
        """Handle '1' command to view overlaps when in manual_time_selection stage"""
        # Transition back to collecting_availability to show overlaps
        planner.workflow_stage = 'collecting_availability'
        event.transition_to_stage('collecting_availability')
        db.session.add(planner)
        db.session.commit()
        
        # Use AvailabilityTrackingHandler to show overlaps
        from app.handlers.availability_tracking_handler import AvailabilityTrackingHandler
        handler = AvailabilityTrackingHandler()
        return handler._handle_pick_time_command(planner, event)
