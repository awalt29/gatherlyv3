from app import db
from app.models import Guest, Availability, Contact
from app.services.ai_service import AIService
from app.services.preference_service import PreferenceService
from app.utils.date_formatter import DateTimeFormatter
from datetime import datetime, time
import re
import logging

logger = logging.getLogger(__name__)

class GuestAvailabilityHandler:
    """Handler for guest availability collection workflow with AI and preference learning"""
    
    def __init__(self):
        """Initialize with AI and preference services"""
        self.ai_service = AIService()
        self.preference_service = PreferenceService()
    
    def handle_message(self, guest_state, message: str) -> str:
        """
        Handle guest availability messages.
        
        Args:
            guest_state: GuestState model instance
            message: Guest's message
            
        Returns:
            str: Response message
        """
        try:
            message_clean = message.strip()
            
            logger.info(f"Guest state {guest_state.id} is in state '{guest_state.current_state}' handling message: '{message_clean}'")
            
            # Route based on current guest state
            if guest_state.current_state == 'awaiting_availability':
                return self._handle_availability_input(guest_state, message_clean)
            elif guest_state.current_state == 'awaiting_availability_confirmation':
                return self._handle_availability_confirmation(guest_state, message_clean)
            elif guest_state.current_state == 'awaiting_preferences':
                return self._handle_preferences_input(guest_state, message_clean)
            elif guest_state.current_state == 'awaiting_final_confirmation':
                return self._handle_final_confirmation(guest_state, message_clean)
            elif guest_state.current_state == 'awaiting_edit_plan_choice':
                return self._handle_edit_plan_choice(guest_state, message_clean)
            elif guest_state.current_state == 'awaiting_rsvp':
                return self._handle_awaiting_rsvp(guest_state, message_clean)
            else:
                # Unknown state, reset to availability
                guest_state.transition_to_state('awaiting_availability')
                db.session.commit()
                return self._send_availability_request(guest_state)
                
        except Exception as e:
            logger.error(f"Error in guest availability handler: {e}")
            return "Sorry, something went wrong. Please try again or contact the event organizer directly."
    
    def _handle_availability_input(self, guest_state, message: str) -> str:
        """Handle initial availability input from guest"""
        message_lower = message.lower()
        
        # Handle "busy" response
        if message_lower in ['busy', 'not available', 'cant make it', "can't make it"]:
            return self._handle_busy_response(guest_state)
        
        # Handle questions about the event
        if any(word in message_lower for word in ['what', 'when', 'where', 'who', 'why']):
            return self._handle_event_question(guest_state)
        
        # Parse availability
        availability_data = self._parse_availability_input(message, guest_state)
        
        if not availability_data:
            return self._invalid_availability_response(guest_state)
        
        # Store parsed availability in guest state (overwrites any existing availability)
        guest_state.set_state_data('availability', availability_data)
        
        # Preserve existing preferences when changing availability
        existing_preferences = guest_state.get_state_data('preferences', '')
        if existing_preferences:
            logger.info(f"Preserving existing preferences: '{existing_preferences}'")
        
        # If user already has preferences, go directly to final confirmation
        if existing_preferences:
            guest_state.transition_to_state('awaiting_final_confirmation')
            db.session.commit()
            return self._show_final_confirmation(guest_state, existing_preferences)
        else:
            # First time entering availability - show options
            guest_state.transition_to_state('awaiting_availability_confirmation')
            db.session.commit()
            # Extract and save preferences from the response
            self._extract_and_save_preferences(guest_state, message)
            return self._show_availability_confirmation(guest_state, availability_data)
    
    def _handle_availability_confirmation(self, guest_state, message: str) -> str:
        """Handle availability confirmation options (1, 2, or 3)"""
        message_clean = message.strip()
        
        if message_clean == '1':
            # Continue to preferences
            guest_state.transition_to_state('awaiting_preferences')
            db.session.commit()
            return """Great! \n\n What would you like to do?

Examples:
- "Let's do something outdoors"
- "Drinks"
- "Italian food"
- "No preference"

Just reply with your thoughts! 💭"""
        elif message_clean == '2':
            # Change availability
            guest_state.transition_to_state('awaiting_availability')
            db.session.commit()
            return """Please enter your updated availability:

Examples:
- I'm free Friday 2-6pm and Saturday after 4pm
- Friday 2-6, Saturday evening, Sunday after 4
- 'Busy' 

Just reply with your availability! 📅"""
        elif message_clean == '3':
            # Skip preferences and send as-is
            guest_state.set_state_data('preferences', '')  # No preferences
            guest_state.transition_to_state('awaiting_final_confirmation')
            db.session.commit()
            
            # Show final confirmation without preferences
            availability_data = guest_state.get_state_data('availability', {})
            return self._show_final_confirmation_no_preferences(guest_state, availability_data)
        else:
            return """Please choose an option:

1. Add a preference
2. Change availability
3. Send availability

Reply with 1, 2, or 3."""
    
    def _handle_edit_plan_choice(self, guest_state, message: str) -> str:
        """Handle edit/plan choice after completing availability"""
        message_lower = message.lower().strip()
        
        if message_lower == 'edit':
            # Go back to availability editing
            guest_state.transition_to_state('awaiting_availability')
            db.session.commit()
            return self._send_availability_request(guest_state)
            
        elif message_lower == 'plan':
            # Clean up guest state and transition to planner
            guest_state.delete()
            
            # Get or create planner and transition to planning
            from app.models import Planner
            from app.routes.sms import get_or_create_planner
            planner, is_new = get_or_create_planner(guest_state.phone_number)
            
            if is_new:
                return "Welcome to Gatherly! What's your name?"
            else:
                return "Let's plan your event! What's your name?" if not planner.name else "Let's plan your event!"
                
        else:
            return """Please choose an option:

Reply 'edit' to change your availability and preferences, or 'plan' to plan your own event."""
    
    def _parse_availability_input(self, message: str, guest_state) -> dict:
        """
        Parse availability input using AI first, then fallback to simple parsing.
        
        Args:
            message: Guest's availability message
            guest_state: GuestState instance for context
            
        Returns:
            dict: Parsed availability data
        """
        # Get event dates for context
        event_dates = guest_state.event.get_workflow_data('dates', []) if guest_state.event else []
        
        # Try AI parsing first
        if self.ai_service.is_enabled() and event_dates:
            ai_result = self.ai_service.parse_availability_with_ai(message, event_dates)
            if ai_result and ai_result.get('success'):
                availability_dates = ai_result.get('available_dates', [])
                if availability_dates:
                    logger.info(f"AI successfully parsed availability: {len(availability_dates)} time slots")
                    return {'available_dates': availability_dates}
        
        # Fallback to simple regex parsing
        logger.debug("Using regex fallback for availability parsing")
        return self._simple_parse_availability(message, guest_state)
    
    def _extract_and_save_preferences(self, guest_state, message: str):
        """Extract and save preferences from guest response"""
        try:
            # Get contact information
            guest = Guest.query.get(guest_state.guest_id) if guest_state.guest_id else None
            if not guest:
                return
            
            contact = Contact.query.filter_by(
                planner_id=guest.event.planner_id,
                phone_number=guest.phone_number
            ).first()
            
            if contact:
                # Extract preferences using the preference service
                preference = self.preference_service.extract_preferences_from_availability_response(
                    contact_id=contact.id,
                    event_id=guest_state.event_id,
                    response_text=message
                )
                
                if preference:
                    logger.info(f"Saved preferences for contact {contact.id} from availability response")
                    
        except Exception as e:
            logger.error(f"Error extracting preferences: {e}")
    
    def _simple_parse_availability(self, message: str, guest_state) -> dict:
        """
        Simple availability parsing for Phase 3.
        
        Args:
            message: Availability message
            guest_state: Guest state with event context
            
        Returns:
            dict: Parsed availability data
        """
        # Clean message: remove emojis and normalize
        import re
        # Remove emojis using regex pattern for common emoji ranges
        emoji_pattern = re.compile("["
                                 "\U0001F600-\U0001F64F"  # emoticons
                                 "\U0001F300-\U0001F5FF"  # symbols & pictographs
                                 "\U0001F680-\U0001F6FF"  # transport & map symbols
                                 "\U0001F1E0-\U0001F1FF"  # flags (iOS)
                                 "\U00002702-\U000027B0"
                                 "\U000024C2-\U0001F251"
                                 "]+", flags=re.UNICODE)
        
        message_clean = emoji_pattern.sub('', message).strip()
        message_lower = message_clean.lower().strip()
        
        # Get event dates from the event
        event = guest_state.event
        event_dates = event.get_workflow_data('dates', [])
        
        if not event_dates:
            # Fallback - assume single day event
            event_dates = [datetime.now().date().isoformat()]
        
        parsed_slots = []
        
        # Handle "all day" responses
        if any(phrase in message_lower for phrase in ['all day', 'anytime', 'any time', 'whole day']):
            for date_str in event_dates:
                try:
                    date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
                    parsed_slots.append({
                        'date': date_str,
                        'all_day': True,
                        'start_time': None,
                        'end_time': None
                    })
                except ValueError:
                    continue
            
            if parsed_slots:
                return {'success': True, 'available_dates': parsed_slots}
        
        # Handle time ranges like "2-6pm", "after 3pm", "morning", "evening"
        time_patterns = {
            r'(\d{1,2})\s*-\s*(\d{1,2})\s*pm': lambda m: (f"{m.group(1)}:00", f"{m.group(2)}:00", 'pm', 'pm'),
            r'(\d{1,2})\s*-\s*(\d{1,2})\s*am': lambda m: (f"{m.group(1)}:00", f"{m.group(2)}:00", 'am', 'am'),
            r'(\d{1,2})\s*pm\s*-\s*(\d{1,2})\s*pm': lambda m: (f"{m.group(1)}:00", f"{m.group(2)}:00", 'pm', 'pm'),
            r'after\s+(\d{1,2})\s*pm': lambda m: (f"{m.group(1)}:00", "23:59", 'pm', '24h'),
            r'after\s+(\d{1,2})\s*am': lambda m: (f"{m.group(1)}:00", "23:59", 'am', '24h'),
            r'before\s+(\d{1,2})\s*pm': lambda m: ("08:00", f"{m.group(1)}:00", '24h', 'pm'),
            r'morning': lambda m: ("08:00", "12:00", '24h', '24h'),
            r'afternoon': lambda m: ("12:00", "18:00", '24h', '24h'),
            r'evening': lambda m: ("18:00", "23:00", '24h', '24h'),
        }
        
        for pattern, parser in time_patterns.items():
            match = re.search(pattern, message_lower)
            if match:
                try:
                    start_str, end_str, start_period, end_period = parser(match)
                    
                    # Convert to 24-hour format
                    start_time = self._convert_to_24h(start_str, start_period)
                    end_time = self._convert_to_24h(end_str, end_period)
                    
                    # Apply to all event dates (simplified for Phase 3)
                    for date_str in event_dates:
                        try:
                            date_obj = datetime.strptime(date_str, '%Y-%m-%d').date()
                            parsed_slots.append({
                                'date': date_str,
                                'all_day': False,
                                'start_time': start_time,
                                'end_time': end_time
                            })
                        except ValueError:
                            continue
                    
                    if parsed_slots:
                        return {'success': True, 'available_dates': parsed_slots}
                        
                except Exception as e:
                    logger.error(f"Error parsing time: {e}")
                    continue
        
        # If no patterns matched, return None for invalid input
        return None
    
    def _convert_to_24h(self, time_str: str, period: str) -> str:
        """Convert time to 24-hour format"""
        if period == '24h':
            return time_str
        
        try:
            if ':' in time_str:
                hour, minute = time_str.split(':')
            else:
                hour, minute = time_str, '00'
            
            hour = int(hour)
            
            if period == 'pm' and hour != 12:
                hour += 12
            elif period == 'am' and hour == 12:
                hour = 0
            
            return f"{hour:02d}:{minute}"
            
        except (ValueError, AttributeError):
            return time_str
    
    def _show_availability_confirmation(self, guest_state, availability_data) -> str:
        """Show parsed availability for confirmation"""
        slots = availability_data.get('available_dates', [])
        
        if not slots:
            return "I couldn't parse your availability. Please try again."
        
        availability_text = ""
        for slot in slots:
            try:
                date_obj = DateTimeFormatter.parse_date_from_string(slot['date'])
                if not date_obj:
                    continue
                
                start_time = DateTimeFormatter.parse_time_from_string(slot.get('start_time'))
                end_time = DateTimeFormatter.parse_time_from_string(slot.get('end_time'))
                all_day = slot.get('all_day', False)
                
                availability_display = DateTimeFormatter.format_availability_display(
                    date_obj, start_time, end_time, all_day
                )
                availability_text += f"- {availability_display}\n"
            except (ValueError, KeyError):
                continue
        
        return f"""Got it! Here's what I recorded:

📅 Your availability:
{availability_text}
What would you like to do next?

1. Add a preference
2. Change availability
3. Send Availability

Reply with 1, 2, or 3."""
    
    def _handle_edit_plan_choice(self, guest_state, message: str) -> str:
        """Handle edit/plan choice after completing availability"""
        message_lower = message.lower().strip()
        
        if message_lower == 'edit':
            # Go back to availability editing
            guest_state.transition_to_state('awaiting_availability')
            db.session.commit()
            return self._send_availability_request(guest_state)
            
        elif message_lower == 'plan':
            # Clean up guest state and transition to planner
            guest_state.delete()
            
            # Get or create planner and transition to planning
            from app.models import Planner
            from app.routes.sms import get_or_create_planner
            planner, is_new = get_or_create_planner(guest_state.phone_number)
            
            if is_new:
                return "Welcome to Gatherly! What's your name?"
            else:
                return "Let's plan your event! What's your name?" if not planner.name else "Let's plan your event!"
                
        else:
            return """Please choose an option:

Reply 'edit' to change your availability and preferences, or 'plan' to plan your own event."""
    
    def _format_time_display(self, time_str: str) -> str:
        """Format time for display"""
        try:
            if time_str == "23:59":
                return "11:59pm"
            
            hour, minute = time_str.split(':')
            hour = int(hour)
            
            if hour == 0:
                return f"12:{minute}am"
            elif hour < 12:
                return f"{hour}:{minute}am"
            elif hour == 12:
                return f"12:{minute}pm"
            else:
                return f"{hour-12}:{minute}pm"
                
        except (ValueError, AttributeError):
            return time_str
    
    def _handle_preferences_input(self, guest_state, message: str) -> str:
        """Handle activity preferences input"""
        logger.info(f"Handling preferences input: '{message}' for guest state {guest_state.id}")
        
        # Store preferences
        guest_state.set_state_data('preferences', message)
        logger.info(f"Saved preferences to guest_state: '{message}'")
        
        guest_state.transition_to_state('awaiting_final_confirmation')
        db.session.commit()
        
        # Show final confirmation with preferences
        return self._show_final_confirmation(guest_state, message)
    
    def _handle_final_confirmation(self, guest_state, message: str) -> str:
        """Handle final confirmation options"""
        message_clean = message.strip()
        
        if message_clean == '1':
            return self._submit_availability(guest_state)
        elif message_clean == '2':
            # Return to availability input with concise message
            guest_state.transition_to_state('awaiting_availability')
            db.session.commit()
            return """Please enter your updated availability:

Examples:
- I'm free Friday 2-6pm and Saturday after 4pm
- Friday 2-6, Saturday evening, Sunday after 4
- 'Busy' 

Just reply with your availability! 📅"""
        elif message_clean == '3':
            # Return to preferences input
            guest_state.transition_to_state('awaiting_preferences')
            db.session.commit()
            return """Any preferences for the hangout? For example:
- "Let's do something outdoors"
- "I'd prefer somewhere quiet to chat"
- "I'm up for anything!"
- "No preferences"

Just reply with your thoughts! 💭"""
        else:
            return """Please choose an option:

1. Send to planner
2. Change my availability
3. Change my preferences

Reply with 1, 2, or 3."""
    
    def _handle_edit_plan_choice(self, guest_state, message: str) -> str:
        """Handle edit/plan choice after completing availability"""
        message_lower = message.lower().strip()
        
        if message_lower == 'edit':
            # Go back to availability editing
            guest_state.transition_to_state('awaiting_availability')
            db.session.commit()
            return self._send_availability_request(guest_state)
            
        elif message_lower == 'plan':
            # Clean up guest state and transition to planner
            guest_state.delete()
            
            # Get or create planner and transition to planning
            from app.models import Planner
            from app.routes.sms import get_or_create_planner
            planner, is_new = get_or_create_planner(guest_state.phone_number)
            
            if is_new:
                return "Welcome to Gatherly! What's your name?"
            else:
                return "Let's plan your event! What's your name?" if not planner.name else "Let's plan your event!"
                
        else:
            return """Please choose an option:

Reply 'edit' to change your availability and preferences, or 'plan' to plan your own event."""
    
    def _submit_availability(self, guest_state) -> str:
        """Submit availability to database and notify planner"""
        try:
            # Find the guest record
            event = guest_state.event
            guest = Guest.query.filter_by(
                event_id=event.id,
                phone_number=guest_state.phone_number
            ).first()
            
            if not guest:
                return "Sorry, I couldn't find your guest record. Please contact the event organizer."
            
            # Save availability to database
            availability_data = guest_state.get_state_data('availability', {})
            slots = availability_data.get('available_dates', [])
            
            # IMPORTANT: Clear all existing availability records for this guest/event first
            # This ensures old records don't persist when guest changes their availability
            from app.models.availability import Availability
            existing_records = Availability.query.filter_by(
                guest_id=guest.id,
                event_id=event.id
            ).all()
            
            for record in existing_records:
                db.session.delete(record)
            
            logger.info(f"Cleared {len(existing_records)} existing availability records for guest {guest.id}")
            
            for slot in slots:
                try:
                    date_obj = datetime.strptime(slot['date'], '%Y-%m-%d').date()
                    
                    if slot['all_day']:
                        Availability.create_or_update(
                            guest_id=guest.id,
                            event_id=event.id,
                            date=date_obj,
                            all_day=True
                        )
                    else:
                        start_time_obj = datetime.strptime(slot['start_time'], '%H:%M').time()
                        end_time_obj = datetime.strptime(slot['end_time'], '%H:%M').time()
                        
                        Availability.create_or_update(
                            guest_id=guest.id,
                            event_id=event.id,
                            date=date_obj,
                            start_time=start_time_obj,
                            end_time=end_time_obj,
                            all_day=False
                        )
                except ValueError as e:
                    logger.error(f"Error saving availability slot: {e}")
                    continue
            
            # Save preferences
            preferences = guest_state.get_state_data('preferences', '')
            logger.info(f"Retrieved preferences from guest_state: '{preferences}'")
            
            if preferences and preferences.strip() and preferences.lower() not in ['no preferences', 'none', 'nothing', 'no', '']:
                guest.preferences = preferences.strip()
                guest.preferences_provided = True
                logger.info(f"Saved preferences to guest: '{preferences.strip()}'")
            else:
                logger.info(f"No valid preferences to save (got: '{preferences}')")
            
            # Mark guest as having provided availability
            guest.mark_availability_provided(preferences)
            db.session.commit()
            
            # Send notification to planner (Phase 3 implementation)
            self._notify_planner(event, guest)
            
            # Transition to awaiting_rsvp stage so they can respond to final invitations
            guest_state.transition_to_state('awaiting_rsvp')
            db.session.commit()
            
            return """Perfect! I've sent your availability and preferences to the event organizer. They'll let everyone know once they pick the final time! 🎉

You'll receive a final invitation with event details once everything is confirmed.

Reply 'edit' to change your availability and preferences, or 'plan' to plan your own event."""
            
        except Exception as e:
            logger.error(f"Error submitting availability: {e}")
            return "Sorry, something went wrong saving your availability. Please try again or contact the event organizer."
    
    def _notify_planner(self, event, guest):
        """Send notification to planner about guest response"""
        from app.services.sms_service import SMSService
        
        # Format availability for planner notification using shorthand format
        availabilities = Availability.get_for_guest_and_event(guest.id, event.id)
        availability_text = ""
        
        for avail in availabilities:
            availability_text += f"- {avail.format_availability_display()}\n"
        
        # Count responses
        total_guests = len(event.guests)
        responded_guests = len([g for g in event.guests if g.availability_provided])
        pending_guests = total_guests - responded_guests
        
        # Build notification message
        notification = f"""✅ {guest.name} has provided their availability:

{availability_text}\n"""
        
        # Show current preferences (priority) or fallback to AI-learned preferences
        if guest.preferences:
            # Show current/fresh preferences from this response
            notification += f"💭 Preferences:\n \"{guest.preferences}\"\n\n"
        else:
            # Fallback: Show AI-learned historical preferences if no current preferences
            from app.models import Contact, ContactPreference
            contact = Contact.query.filter_by(
                planner_id=event.planner_id, 
                phone_number=guest.phone_number
            ).first()
            
            if contact:
                learned_prefs = ContactPreference.query.filter_by(
                    contact_id=contact.id,
                    event_id=event.id
                ).all()
                
                if learned_prefs:
                    notification += f"🤖 AI Learned: {', '.join([p.preference_text for p in learned_prefs])}\n\n"
                else:
                    notification += "\n"
            else:
                notification += "\n"
        
        notification += f"📊 {responded_guests}/{total_guests} guests have responded"
        
        if pending_guests > 0:
            notification += f"\n⏳ Waiting for {pending_guests} more guest{'s' if pending_guests != 1 else ''}"
            notification += "\n\nPress 1 to view current overlaps"
        else:
            notification += "\n🎉 Everyone has responded!\n\nPress 1 to view current overlaps"
        
        # Transition planner back to collecting_availability stage so they can use overlap commands
        planner = event.planner
        if planner.workflow_stage == 'manual_time_selection':
            planner.workflow_stage = 'collecting_availability'
            event.transition_to_stage('collecting_availability')
            db.session.add(planner)
            db.session.commit()
            logger.info(f"Transitioned planner back to collecting_availability stage after guest response")
        
        # Send SMS to planner
        sms_service = SMSService()
        sms_service.send_sms(event.planner.phone_number, notification)
        
        logger.info(f"Sent availability notification to planner {event.planner.phone_number}")
    
    def _handle_busy_response(self, guest_state) -> str:
        """Handle when guest is not available"""
        # Clean up guest state
        guest_state.delete()
        
        return """Thanks for letting us know you're not available. The event organizer will see your response.

If your schedule changes, feel free to reach out to them directly!"""
    
    def _handle_event_question(self, guest_state) -> str:
        """Handle questions about the event"""
        event = guest_state.event
        dates_text = event.get_workflow_data('dates_text', 'the selected dates')
        
        # Get other guest names
        other_guests = [g.name for g in event.guests if g.phone_number != guest_state.phone_number]
        
        if other_guests:
            if len(other_guests) == 1:
                guest_text = other_guests[0]
            else:
                guest_text = ', '.join(other_guests[:-1]) + f" and {other_guests[-1]}"
        else:
            guest_text = "other guests"
        
        return f"""{event.planner.name} is organizing a hangout! Here are the proposed dates:

- {dates_text}

👥 With: {guest_text}

Please reply with your availability for these dates."""
    
    def _invalid_availability_response(self, guest_state) -> str:
        """Response for invalid availability input"""
        return """I couldn't understand your availability. Please try again with something like:

• 'Friday 2-6pm, Saturday after 4pm'
• 'Friday all day, Saturday evening'
• 'Friday after 3pm'
• 'Busy' (if you're not available)

Reply with your availability:"""
    
    def _send_availability_request(self, guest_state) -> str:
        """Send initial availability request - matches requirements format exactly"""
        event = guest_state.event
        
        # Get guest name for personalized greeting
        guest = None
        for g in event.guests:
            if g.phone_number == guest_state.phone_number:
                guest = g
                break
        
        guest_name = guest.name if guest else "there"
        
        # Format dates as individual list items (like requirements)
        dates = event.get_workflow_data('dates', [])
        if dates:
            date_lines = []
            for date_str in dates:
                try:
                    from datetime import datetime
                    date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                    formatted_date = date_obj.strftime('%A, %B %-d')
                    date_lines.append(f"- {formatted_date}")
                except ValueError:
                    date_lines.append(f"- {date_str}")
            dates_list = "\n".join(date_lines)
        else:
            dates_list = "- the selected dates"
        
        # Get other guest names
        other_guests = [g.name for g in event.guests if g.phone_number != guest_state.phone_number]
        
        if other_guests:
            if len(other_guests) == 1:
                guest_text = other_guests[0]
            else:
                guest_text = ', '.join(other_guests[:-1]) + f" and {other_guests[-1]}"
        else:
            guest_text = "other guests"
        
        return f"""Hi {guest_name}! {event.planner.name} wants to hang out on one of these days:

{dates_list}

👥 With: {guest_text}

Reply with your availability and we'll find common times!🗓️ 

You can say things like:

- I'm free Friday 2-6pm and Saturday after 4pm
- Friday 2-6, Saturday evening, Sunday after 4
- 'Busy' """
    
    def _show_final_confirmation_no_preferences(self, guest_state, availability_data) -> str:
        """Show final confirmation without preferences using shorthand format"""
        slots = availability_data.get('available_dates', [])
        
        availability_text = ""
        for slot in slots:
            try:
                date_obj = DateTimeFormatter.parse_date_from_string(slot['date'])
                if not date_obj:
                    continue
                
                start_time = DateTimeFormatter.parse_time_from_string(slot.get('start_time'))
                end_time = DateTimeFormatter.parse_time_from_string(slot.get('end_time'))
                all_day = slot.get('all_day', False)
                
                availability_display = DateTimeFormatter.format_availability_display(
                    date_obj, start_time, end_time, all_day
                )
                availability_text += f"- {availability_display}\n"
            except (ValueError, KeyError):
                continue
        
        return f"""Perfect! Here's your response:

📅 Your availability:
{availability_text}
💭 Preferences: None specified

1. Send to planner
2. Change my availability
3. Add preferences

Reply with 1, 2, or 3."""
    
    def _handle_edit_plan_choice(self, guest_state, message: str) -> str:
        """Handle edit/plan choice after completing availability"""
        message_lower = message.lower().strip()
        
        if message_lower == 'edit':
            # Go back to availability editing
            guest_state.transition_to_state('awaiting_availability')
            db.session.commit()
            return self._send_availability_request(guest_state)
            
        elif message_lower == 'plan':
            # Clean up guest state and transition to planner
            guest_state.delete()
            
            # Get or create planner and transition to planning
            from app.models import Planner
            from app.routes.sms import get_or_create_planner
            planner, is_new = get_or_create_planner(guest_state.phone_number)
            
            if is_new:
                return "Welcome to Gatherly! What's your name?"
            else:
                return "Let's plan your event! What's your name?" if not planner.name else "Let's plan your event!"
                
        else:
            return """Please choose an option:

Reply 'edit' to change your availability and preferences, or 'plan' to plan your own event."""
    
    def _show_final_confirmation(self, guest_state, preferences: str) -> str:
        """Show final confirmation with availability and preferences"""
        availability_data = guest_state.get_state_data('availability', {})
        slots = availability_data.get('available_dates', [])
        
        availability_text = ""
        for slot in slots:
            try:
                date_obj = DateTimeFormatter.parse_date_from_string(slot['date'])
                if not date_obj:
                    continue
                
                start_time = DateTimeFormatter.parse_time_from_string(slot.get('start_time'))
                end_time = DateTimeFormatter.parse_time_from_string(slot.get('end_time'))
                all_day = slot.get('all_day', False)
                
                availability_display = DateTimeFormatter.format_availability_display(
                    date_obj, start_time, end_time, all_day
                )
                availability_text += f"- {availability_display}\n"
            except (ValueError, KeyError):
                continue
        
        return f"""Perfect! Here's your complete response:

📅 Your availability:
{availability_text}
💭 Your preferences:
"{preferences}"

1. Send to planner
2. Change my availability
3. Change my preferences

Reply with 1, 2, or 3."""
    
    def _handle_edit_plan_choice(self, guest_state, message: str) -> str:
        """Handle edit/plan choice after completing availability"""
        message_lower = message.lower().strip()
        
        if message_lower == 'edit':
            # Go back to availability editing
            guest_state.transition_to_state('awaiting_availability')
            db.session.commit()
            return self._send_availability_request(guest_state)
            
        elif message_lower == 'plan':
            # Clean up guest state and transition to planner
            guest_state.delete()
            
            # Get or create planner and transition to planning
            from app.models import Planner
            from app.routes.sms import get_or_create_planner
            planner, is_new = get_or_create_planner(guest_state.phone_number)
            
            if is_new:
                return "Welcome to Gatherly! What's your name?"
            else:
                return "Let's plan your event! What's your name?" if not planner.name else "Let's plan your event!"
                
        else:
            return """Please choose an option:

Reply 'edit' to change your availability and preferences, or 'plan' to plan your own event."""
    def _handle_awaiting_rsvp(self, guest_state, message: str) -> str:
        """Handle messages when guest is awaiting RSVP (before or after invitations sent)"""
        message_lower = message.lower().strip()
        
        # Handle edit/plan commands
        if message_lower == 'edit':
            # Go back to availability editing
            guest_state.transition_to_state('awaiting_availability')
            db.session.commit()
            return self._send_availability_request(guest_state)
            
        elif message_lower == 'plan':
            # Clean up guest state and transition to planner
            guest_state.delete()
            
            # Get or create planner and transition to planning
            from app.models import Planner
            from app.routes.sms import get_or_create_planner
            planner, is_new = get_or_create_planner(guest_state.phone_number)
            
            if is_new:
                return "Welcome to Gatherly! What's your name?"
            else:
                return "Let's plan your event! What's your name?" if not planner.name else "Let's plan your event!"
        
        # Check if invitations have been sent
        event = guest_state.event
        if not event.invitations_sent:
            # Invitations not sent yet - allow availability responses and edit/plan commands
            # Check if this looks like an availability response
            if self._looks_like_availability_response(message):
                # Process as availability response
                return self._process_availability_response(guest_state, message)
            else:
                # Not an availability response, show edit/plan options
                return """I didn't understand that response. Please reply with your availability (e.g., "Friday 2-6pm") or:

Reply 'edit' to change your availability and preferences, or 'plan' to plan your own event."""
        
        # Invitations have been sent - process the RSVP response
        from app.handlers.rsvp_handler import RSVPHandler
        rsvp_handler = RSVPHandler()
        rsvp_response = rsvp_handler.handle_rsvp(guest_state.phone_number, message)
        
        if rsvp_response:
            # RSVP was successfully processed, clean up guest state
            guest_state.delete()
            return rsvp_response
        else:
            # Not a valid RSVP response, show edit/plan options
            return """I didn't understand that response. Please reply with:
• "Yes" to confirm attendance
• "No" if you can't make it  
• "Maybe" if you're unsure

Or reply 'edit' to change your availability and preferences, or 'plan' to plan your own event."""
    
    def _looks_like_availability_response(self, message: str) -> bool:
        """Check if message looks like an availability response"""
        message_lower = message.lower().strip()
        
        # Check for common availability keywords
        availability_keywords = [
            'friday', 'saturday', 'sunday', 'monday', 'tuesday', 'wednesday', 'thursday',
            'morning', 'afternoon', 'evening', 'night', 'am', 'pm', 'busy', 'free',
            'available', 'unavailable', 'can', 'cannot', 'can\'t', 'cant'
        ]
        
        # Check for time patterns
        time_patterns = [
            r'\d{1,2}:\d{2}',  # 2:30, 14:30
            r'\d{1,2}[ap]m',   # 2pm, 2am
            r'\d{1,2}-\d{1,2}', # 2-4, 14-16
        ]
        
        import re
        has_time_pattern = any(re.search(pattern, message_lower) for pattern in time_patterns)
        has_availability_keyword = any(keyword in message_lower for keyword in availability_keywords)
        
        return has_time_pattern or has_availability_keyword
    
    def _process_availability_response(self, guest_state, message: str) -> str:
        """Process availability response when in awaiting_rsvp state"""
        # Transition back to awaiting_availability to process the response
        guest_state.transition_to_state('awaiting_availability')
        db.session.commit()
        
        # Process the availability response using the normal flow
        return self._handle_availability_input(guest_state, message)