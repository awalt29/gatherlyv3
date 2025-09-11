from app import db
from app.utils.date_formatter import DateTimeFormatter
import logging

logger = logging.getLogger(__name__)

class FinalConfirmationHandler:
    """Handler for final event confirmation"""
    
    def handle_message(self, planner, message: str) -> str:
        """
        Handle final confirmation options.
        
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
            
            # Check if we're in edit sub-menu mode
            if event.get_workflow_data('in_edit_menu'):
                return self._handle_edit_submenu(event, message_clean, message_lower)
            
            # Check if we're in manual date entry mode
            if event.get_workflow_data('manual_date_entry'):
                return self._handle_manual_date_entry(event, message_clean)
            
            # Check if we're in guest removal mode
            if event.get_workflow_data('removing_guests'):
                return self._process_guest_removal(event, message_clean)
            
            # Check if we're in adding guests from edit mode
            if event.get_workflow_data('adding_guests_from_edit'):
                return self._process_guest_addition_from_edit(event, message_clean)
            
            # Handle main menu options
            if message_clean == '1':
                return self._handle_send_invitations(event)
            elif message_clean == '2':
                return self._handle_edit_details(event)
            elif message_clean == '3':
                return self._handle_pick_different_venue(planner, event)
            elif message_lower.startswith('edit'):
                return self._handle_edit_command(event, message_lower)
            else:
                return self._invalid_option_response(event)
                
        except Exception as e:
            logger.error(f"Error in final confirmation: {e}", exc_info=True)
            return "Sorry, something went wrong. Please try again."
    
    def _handle_send_invitations(self, event):
        """Handle option 1: Send invitations"""
        from app.services.sms_service import SMSService
        
        # Get event details
        selected_time = event.get_workflow_data('selected_time', {})
        activity = event.get_workflow_data('activity', 'your activity')
        venue_name = event.get_workflow_data('venue', 'the venue')
        venue_link = event.get_workflow_data('venue_link', '')
        guests = event.guests
        
        # Format date and time for invitation
        if selected_time:
            if selected_time.get('display_text'):
                # Manual time selection
                datetime_display = selected_time.get('display_text')
            else:
                # Overlap-based selection
                date_str = selected_time.get('date', '')
                start_time = selected_time.get('start_time', '') or selected_time.get('time', '')
                end_time = selected_time.get('end_time', '')
                
                try:
                    date_obj = DateTimeFormatter.parse_date_from_string(date_str)
                    start_time_obj = DateTimeFormatter.parse_time_from_string(start_time) if start_time else None
                    end_time_obj = DateTimeFormatter.parse_time_from_string(end_time) if end_time else None
                    
                    if date_obj:
                        datetime_display = DateTimeFormatter.format_invitation_datetime(
                            date_obj, start_time_obj, end_time_obj
                        )
                    else:
                        datetime_display = event.get_workflow_data('dates_text', 'the event time')
                except (ValueError, TypeError) as e:
                    logger.error(f"Error formatting invitation time: {e}")
                    datetime_display = event.get_workflow_data('dates_text', 'the event time')
        else:
            datetime_display = event.get_workflow_data('dates_text', 'the event time')
        
        # Create invitation message
        invitation_message = f"""🎉 You're invited!

{event.planner.name} has organized an event:

📅 {datetime_display}
📍 {venue_name}"""

        if venue_link:
            invitation_message += f"""
🔗 {venue_link}"""

        invitation_message += f"""

Hope to see you there! 🎊

Reply with:
• "Yes" to confirm attendance
• "No" if you can't make it
• "Maybe" if you're unsure"""

        # Send invitations to all guests
        sms_service = SMSService()
        guest_numbers = [guest.phone_number for guest in guests]
        
        if guest_numbers:
            results = sms_service.send_bulk_sms(guest_numbers, invitation_message)
            
            logger.info(f"Event {event.id} invitations sent: {results['success']} success, {results['failed']} failed")
            
            if results['failed'] > 0:
                logger.warning(f"Failed to send invitations to: {results['failed_numbers']}")
        else:
            results = {'success': 0, 'failed': 0}
        
        # Mark event as completed and invitations as sent
        event.status = 'completed'
        event.invitations_sent = True
        
        # Update planner to idle state so they can use global commands
        planner = event.planner
        planner.workflow_stage = 'idle'
        db.session.add(planner)
        db.session.commit()
        
        logger.info(f"Event {event.id} completed and invitations sent")
        
        # Return confirmation to planner (simplified format)
        if results['success'] > 0:
            return """💌 Event Invitations sent

I'll notify you as guests respond!"""
        else:
            return f"""⚠️ Event saved but invitations failed to send.

Your event: {datetime_display} at {venue_name}
Guests: {', '.join([g.name for g in guests])}

Please check your Twilio configuration or try again later."""
    
    def _handle_edit_details(self, event):
        """Handle option 2: Edit details"""
        # Set flag to indicate we're in edit sub-menu
        event.set_workflow_data('in_edit_menu', True)
        db.session.commit()
        
        return """What would you like to edit?

1. Change the date
2. Change the activity
3. Add guests
4. Remove guests

Reply with 1, 2, 3, or 4."""
    
    def _handle_edit_submenu(self, event, message_clean: str, message_lower: str):
        """Handle edit sub-menu responses"""
        # Clear the edit menu flag
        event.set_workflow_data('in_edit_menu', False)
        
        if message_clean == '1':
            return self._edit_date(event)
        elif message_clean == '2':
            return self._edit_activity(event)
        elif message_clean == '3':
            return self._edit_add_guests(event)
        elif message_clean == '4':
            return self._edit_remove_guests(event)
        else:
            # Invalid option, show menu again
            event.set_workflow_data('in_edit_menu', True)
            db.session.commit()
            return """❌ Please choose from the available options.

What would you like to edit?

1. Change the date
2. Change the activity
3. Add guests
4. Remove guests

Reply with 1, 2, 3, or 4."""
    
    def _handle_edit_command(self, event, command: str):
        """Handle specific edit commands"""
        if 'date' in command:
            return self._edit_date(event)
        elif 'activity' in command or 'venue' in command:
            return self._edit_activity(event)
        elif 'add' in command and 'guest' in command:
            return self._edit_add_guests(event)
        elif 'remove' in command and 'guest' in command:
            return self._edit_remove_guests(event)
        else:
            return self._handle_edit_details(event)
    
    def _edit_date(self, event):
        """Edit event date"""
        current_dates = event.get_workflow_data('dates_text', 'current dates')
        
        # Clear edit menu flag and set manual date entry mode
        event.set_workflow_data('in_edit_menu', False)
        event.set_workflow_data('manual_date_entry', True)
        db.session.commit()
        
        return f"""📅 Current date: {current_dates}

Enter new date and time (e.g., 'Friday 9/6 at 2pm', 'Saturday September 7 3pm-6pm'):"""
    
    def _edit_activity(self, event):
        """Edit event activity"""
        # Clear edit menu flag and transition to activity collection
        event.set_workflow_data('in_edit_menu', False)
        event.transition_to_stage('collecting_activity')
        event.planner.workflow_stage = 'collecting_activity'
        db.session.add(event.planner)
        db.session.commit()
        
        return """🍕 Enter a venue/activity (e.g., Joe's Pizza, Hangout at Jude's)

🧠 Or text '1' for activity suggestions"""
    
    def _edit_add_guests(self, event):
        """Add more guests"""
        # Clear edit menu flag and set adding guests mode
        event.set_workflow_data('in_edit_menu', False)
        event.set_workflow_data('adding_guests_from_edit', True)
        db.session.commit()
        
        # Get current guests
        current_guests = [g.name for g in event.guests]
        guest_list = ', '.join(current_guests) if current_guests else "None"
        
        # Get planner's contacts for selection
        planner = event.planner
        contacts = planner.contacts
        if contacts:
            contact_list = ""
            for i, contact in enumerate(contacts, 1):
                contact_list += f"{i}. {contact.name} ({contact.phone_number})\n"
            
            return f"""👥 Current guests: {guest_list}

Add new guests:

Contacts:
{contact_list}Select contacts (e.g. '1,3') or add new guests (e.g. 'Sarah Smith, 123-456-7890').

Add one guest at a time.

Or type 'done' when finished."""
        else:
            return f"""👥 Current guests: {guest_list}

Add new guests with: Name, Phone
(E.g., Sarah Smith, 123-456-7890)

Add one guest at a time.

Or type 'done' when finished."""
    
    def _edit_remove_guests(self, event):
        """Remove guests"""
        guests = event.guests
        if not guests:
            # Clear edit menu flag and return to main menu
            event.set_workflow_data('in_edit_menu', False)
            db.session.commit()
            return "❌ No guests to remove."
        
        # Show guests for removal
        guest_list = ""
        for i, guest in enumerate(guests, 1):
            guest_list += f"{i}. {guest.name}\n"
        
        # Clear edit menu flag and store removal flag
        event.set_workflow_data('in_edit_menu', False)
        event.set_workflow_data('removing_guests', True)
        db.session.commit()
        
        return f"""👥 Current guests:
{guest_list}
Select guests to remove (e.g., '1,3' or '2'):"""
    
    def _handle_manual_date_entry(self, event, message: str):
        """Handle manual date and time entry for editing"""
        try:
            from app.services.ai_service import AIService
            from app.utils.date_formatter import DateTimeFormatter
            
            # Clear manual date entry flag
            event.set_workflow_data('manual_date_entry', False)
            
            # Parse the date and time using AI
            ai_service = AIService()
            if ai_service.is_enabled():
                ai_result = ai_service.parse_datetime_with_ai(message)
                if ai_result and ai_result.get('success'):
                    date_str = ai_result.get('date', '').strip()
                    start_time = ai_result.get('start_time', '').strip()
                    end_time = ai_result.get('end_time', '').strip()
                    
                    if date_str:
                        # Parse the date and times
                        try:
                            date_obj = DateTimeFormatter.parse_date_from_string(date_str)
                            start_time_obj = DateTimeFormatter.parse_time_from_string(start_time) if start_time else None
                            end_time_obj = DateTimeFormatter.parse_time_from_string(end_time) if end_time else None
                            
                            # Create display text - handle single time properly
                            if start_time_obj and end_time_obj:
                                # Time range
                                display_text = DateTimeFormatter.format_datetime_short(date_obj, start_time_obj, end_time_obj)
                            elif start_time_obj:
                                # Single time (not "after", just the time)
                                date_str_formatted = DateTimeFormatter.format_date_short(date_obj)
                                time_str_formatted = DateTimeFormatter.format_time_short(start_time_obj)
                                display_text = f"{date_str_formatted}: {time_str_formatted}"
                            else:
                                # Date only
                                display_text = DateTimeFormatter.format_date_short(date_obj)
                            
                            # Create new selected time data
                            new_selected_time = {
                                'date': date_str,
                                'start_time': start_time,
                                'end_time': end_time,
                                'display_text': display_text
                            }
                            
                            # Update event with new time
                            event.set_workflow_data('selected_time', new_selected_time)
                            event.set_workflow_data('dates_text', new_selected_time['display_text'])
                            db.session.commit()
                            
                            return f"""✅ Date updated to: {new_selected_time['display_text']}

{self._show_final_confirmation(event)}"""
                            
                        except (ValueError, TypeError) as e:
                            logger.error(f"Error parsing manual date entry: {e}")
                            return f"""❌ Couldn't parse that date/time format.

Please try again with a format like:
- 'Friday 9/6 at 2pm'
- 'Saturday September 7 3pm-6pm'
- 'Monday 9/9 2:30pm-4:30pm'

Current date: {event.get_workflow_data('dates_text', 'current dates')}"""
                    else:
                        return f"""❌ Couldn't find a date in your message.

Please try again with a format like:
- 'Friday 9/6 at 2pm'
- 'Saturday September 7 3pm-6pm'
- 'Monday 9/9 2:30pm-4:30pm'

Current date: {event.get_workflow_data('dates_text', 'current dates')}"""
                else:
                    return f"""❌ Couldn't parse that date/time format.

Please try again with a format like:
- 'Friday 9/6 at 2pm'
- 'Saturday September 7 3pm-6pm'
- 'Monday 9/9 2:30pm-4:30pm'

Current date: {event.get_workflow_data('dates_text', 'current dates')}"""
            else:
                return f"""❌ Date parsing service unavailable.

Please try again with a format like:
- 'Friday 9/6 at 2pm'
- 'Saturday September 7 3pm-6pm'
- 'Monday 9/9 2:30pm-4:30pm'

Current date: {event.get_workflow_data('dates_text', 'current dates')}"""
                
        except Exception as e:
            logger.error(f"Error in manual date entry: {e}")
            # Reset the flag on error
            event.set_workflow_data('manual_date_entry', False)
            db.session.commit()
            return f"""❌ Something went wrong updating the date.

Please try again with a format like:
- 'Friday 9/6 at 2pm'
- 'Saturday September 7 3pm-6pm'
- 'Monday 9/9 2:30pm-4:30pm'

Current date: {event.get_workflow_data('dates_text', 'current dates')}"""
    
    def _process_guest_removal(self, event, message: str):
        """Process guest removal selection"""
        try:
            # Handle back command
            if message.lower().strip() == 'back':
                event.set_workflow_data('removing_guests', False)
                event.set_workflow_data('in_edit_menu', True)
                db.session.commit()
                return self._show_edit_menu(event)
            
            # Get current guests - make a copy to avoid modification issues
            guests = list(event.guests)
            if not guests:
                event.set_workflow_data('removing_guests', False)
                db.session.commit()
                return "❌ No guests to remove."
            
            # Parse guest numbers
            guest_numbers = [int(x.strip()) for x in message.split(',')]
            
            logger.info(f"Processing guest removal: {guest_numbers} from {len(guests)} guests")
            
            # Validate numbers
            if any(num < 1 or num > len(guests) for num in guest_numbers):
                return f"❌ Invalid guest numbers. Please select from 1-{len(guests)}."
            
            # Remove selected guests
            removed_guests = []
            
            # Delete guests by ID to avoid index issues
            for num in guest_numbers:
                if 1 <= num <= len(guests):
                    guest = guests[num - 1]
                    removed_guests.append(guest.name)
                    logger.info(f"Removing guest: {guest.name} (ID: {guest.id})")
                    
                    # First delete related records to avoid foreign key constraints
                    from app.models import Availability, GuestState
                    
                    # Delete availability records
                    Availability.query.filter_by(guest_id=guest.id).delete()
                    logger.info(f"Deleted availability records for guest {guest.id}")
                    
                    # Delete guest state records (linked by phone_number and event_id)
                    GuestState.query.filter_by(
                        phone_number=guest.phone_number,
                        event_id=guest.event_id
                    ).delete()
                    logger.info(f"Deleted guest state records for guest {guest.id}")
                    
                    # Now delete the guest
                    db.session.delete(guest)
            
            # Clear removal flag
            event.set_workflow_data('removing_guests', False)
            db.session.commit()
            
            logger.info(f"Successfully removed guests: {removed_guests}")
            
            # Return to final confirmation
            return f"""✅ Removed guests: {', '.join(removed_guests)}

{self._show_final_confirmation(event)}"""
            
        except ValueError as e:
            logger.error(f"ValueError in guest removal: {e}")
            return "❌ Please use valid guest numbers (e.g., '1,3')."
        except IndexError as e:
            logger.error(f"IndexError in guest removal: {e}")
            return "❌ Please use valid guest numbers (e.g., '1,3')."
        except Exception as e:
            logger.error(f"Unexpected error in guest removal: {e}", exc_info=True)
            return "❌ Something went wrong removing guests. Please try again."
    
    def _process_guest_addition_from_edit(self, event, message: str):
        """Process guest addition from edit menu - just adds to invite list, no availability requests"""
        try:
            message_clean = message.strip()
            message_lower = message_clean.lower()
            
            # Handle done command
            if message_lower == 'done':
                # Clear the adding guests flag and return to final confirmation
                event.set_workflow_data('adding_guests_from_edit', False)
                db.session.commit()
                return f"""✅ Finished adding guests.

{self._show_final_confirmation(event)}"""
            
            # Handle numbered contact selection
            if message_clean.isdigit():
                contact_number = int(message_clean)
                planner = event.planner
                contacts = planner.contacts
                
                if 1 <= contact_number <= len(contacts):
                    selected_contact = contacts[contact_number - 1]
                    name = selected_contact.name
                    phone = selected_contact.phone_number
                else:
                    return f"""❌ Please choose from the available contacts (1-{len(contacts)}).

Or type 'done' when finished."""
            else:
                # Try AI parsing first for flexible guest input
                from app.services.ai_service import AIService
                ai_service = AIService()
                name = None
                phone = None
                
                if ai_service.is_enabled():
                    ai_result = ai_service.parse_guest_input_with_ai(message_clean)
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

Or type 'done' when finished."""
                    
                    parts = [part.strip() for part in message_clean.split(',')]
                    if len(parts) != 2:
                        return """Please enter guest details as: Name, Phone

Examples:
- Jane Smith, 555-123-4567
- mike - 5551234567
- Dr. Wilson: (555) 123-4567

Or type 'done' when finished."""
                    
                    name, phone = parts
            
            # Validate phone number
            from app.utils.phone import normalize_phone_number, validate_phone_number
            
            normalized_phone = normalize_phone_number(phone)
            if not validate_phone_number(normalized_phone):
                return f"""Invalid phone number: {phone}

Please enter a valid phone number.

Or type 'done' when finished."""
            
            # Check for duplicates
            from app.models import Guest
            existing_guest = Guest.query.filter_by(
                event_id=event.id,
                phone_number=normalized_phone
            ).first()
            
            if existing_guest:
                return f"""{name} ({phone}) is already invited to this event.

Add a different guest or type 'done' when finished."""
            
            # Create new guest (just add to invite list, no availability request)
            new_guest = Guest(
                event_id=event.id,
                name=name,
                phone_number=normalized_phone,
                availability_provided=False  # They'll get the final invitation
            )
            db.session.add(new_guest)
            
            # Save as contact for future use
            from app.models import Contact
            existing_contact = Contact.query.filter_by(
                planner_id=event.planner.id,
                phone_number=normalized_phone
            ).first()
            
            if not existing_contact:
                new_contact = Contact(
                    planner_id=event.planner.id,
                    name=name,
                    phone_number=normalized_phone
                )
                db.session.add(new_contact)
            
            db.session.commit()
            
            logger.info(f"Added guest {name} to event {event.id} from edit menu")
            
            # Show updated guest list and continue adding
            current_guests = [g.name for g in event.guests]
            guest_list = ', '.join(current_guests)
            
            planner = event.planner
            contacts = planner.contacts
            if contacts:
                contact_list = ""
                for i, contact in enumerate(contacts, 1):
                    contact_list += f"{i}. {contact.name} ({contact.phone_number})\n"
                
                return f"""✅ Added {name} to your event!

👥 Current guests: {guest_list}

Add more guests:

Contacts:
{contact_list}Select contacts (e.g. '1,3') or add new guests (e.g. 'Sarah Smith, 123-456-7890').

Add one guest at a time.

Or type 'done' when finished."""
            else:
                return f"""✅ Added {name} to your event!

👥 Current guests: {guest_list}

Add more guests with: Name, Phone
(E.g., Sarah Smith, 123-456-7890)

Add one guest at a time.

Or type 'done' when finished."""
            
        except Exception as e:
            logger.error(f"Error adding guest from edit menu: {e}")
            return "Sorry, something went wrong adding the guest. Please try again."
    
    def _show_final_confirmation(self, event):
        """Show the final confirmation screen"""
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
    
    def _invalid_option_response(self, event):
        """Response for invalid option"""
        return f"""❌ Please choose from the available options.

{self._show_final_confirmation(event)}"""
    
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
    
    def _handle_pick_different_venue(self, planner, event):
        """Handle option 3: Pick different venue"""
        # Transition back to activity collection
        event.transition_to_stage('collecting_activity')
        planner.workflow_stage = 'collecting_activity'
        db.session.add(planner)
        db.session.commit()
        
        return """What activity are you planning?

Examples:
- 🍣"Sushi in Williamsburg"
- ☕️"Coffee in Tribeca"
- 🎳"Bowling in Queens"

or enter a specific activity."""
