from app import db
from app.models import Guest, Contact
from app.utils import normalize_phone_number, validate_phone_number
from app.utils.phone import format_phone_display
from app.services.ai_service import AIService
import re
import logging

logger = logging.getLogger(__name__)

class GuestCollectionHandler:
    """Handler for collecting event guests"""
    
    def __init__(self):
        """Initialize with AI service"""
        self.ai_service = AIService()
    
    def handle_message(self, planner, message: str) -> str:
        """
        Handle guest collection and related commands.
        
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
            
            # Handle commands
            if message_lower == 'done':
                return self._handle_done_command(event)
            elif message_lower == 'restart':
                return self._handle_restart_command(planner)
            elif message_lower == 'remove contact':
                return self._handle_remove_contact_command(planner, event)
            elif message_lower == 'reset account':
                return self._handle_reset_account_command(planner)
            
            # Handle contact selection (e.g., "1,3" or "1")
            if self._is_contact_selection(message_clean):
                return self._handle_contact_selection(planner, event, message_clean)
            
            # Try AI parsing first for flexible guest input
            if self.ai_service.is_enabled():
                ai_result = self.ai_service.parse_guest_input_with_ai(message_clean)
                if ai_result and ai_result.get('success'):
                    name = ai_result.get('name', '').strip()
                    phone = ai_result.get('phone', '').strip()
                    
                    if name and phone:
                        logger.info(f"AI successfully parsed guest: name='{name}', phone='{phone}'")
                        return self._add_guest_to_event(planner, event, name, phone)
            
            # Fallback: Handle new guest addition (e.g., "John Doe, 123-456-7890")
            if ',' in message_clean:
                return self._handle_new_guest_original(planner, event, message_clean)
            
            # If no comma and AI failed, show helpful error
            return """❌ Please include both name and phone number.

Examples:
- John Doe, 555-123-4567
- mike - 5551234567  
- Dr. Smith: (555) 123-4567
- 555-123-4567 Jane

Try again:"""
            
        except Exception as e:
            logger.error(f"Error in guest collection: {e}")
            return "Sorry, something went wrong. Please try again."
    
    def _is_contact_selection(self, message: str) -> bool:
        """Check if message is contact selection format"""
        # Pattern: "1", "1,3", "1, 3", etc.
        pattern = r'^\s*\d+(\s*,\s*\d+)*\s*$'
        return bool(re.match(pattern, message))
    
    def _handle_contact_selection(self, planner, event, message: str) -> str:
        """Handle contact selection by numbers"""
        try:
            # Check if we're in contact removal mode
            if event.get_workflow_data('removing_contacts'):
                return self._process_contact_removal(planner, event, message)
            
            # Parse contact numbers
            contact_numbers = [int(x.strip()) for x in message.split(',')]
            contacts = planner.contacts
            
            if not contacts:
                return """❌ You don't have any saved contacts yet.

Please add guests with their phone numbers:
Format: Name, Phone Number
Example: John Doe, 123-456-7890"""
            
            # Validate contact numbers
            invalid_numbers = [num for num in contact_numbers if num < 1 or num > len(contacts)]
            if invalid_numbers:
                contact_list = ""
                for i, contact in enumerate(contacts, 1):
                    contact_list += f"{i}. {contact.name} ({contact.phone_number})\n"
                
                return f"""❌ Invalid contact numbers. You have {len(contacts)} saved contacts.

Contacts:
{contact_list}
Select valid numbers (e.g. '1,2') or add new guests."""
            
            # Add selected contacts as guests
            added_guests = []
            for num in contact_numbers:
                contact = contacts[num - 1]  # Convert to 0-based index
                
                # Check if already added
                existing_guest = Guest.query.filter_by(
                    event_id=event.id,
                    phone_number=contact.phone_number
                ).first()
                
                if not existing_guest:
                    guest = Guest(
                        event_id=event.id,
                        name=contact.name,
                        phone_number=contact.phone_number
                    )
                    guest.save()
                    added_guests.append(contact.name)
            
            if not added_guests:
                return "Those contacts are already on the guest list.\n\nAdd different guests or say 'done' when finished."
            
            # Show updated guest list
            return self._show_guest_list_with_contacts(event, planner, added_guests)
            
        except (ValueError, IndexError):
            return "❌ Please use valid contact numbers (e.g., '1,3')."
    

    
    def _add_guest_to_event(self, planner, event, name: str, phone: str) -> str:
        """Add guest to event with validation"""
        try:
            # Validate and normalize phone number
            try:
                normalized_phone = normalize_phone_number(phone)
            except ValueError as e:
                logger.warning(f"Phone validation failed for '{phone}': {e}")
                return f"""❌ Please provide a valid phone number.

You entered: {phone}
Example formats: 555-123-4567, (555) 123-4567, 5551234567

Try again:"""
            
            # Check if guest already exists
            existing_guest = Guest.query.filter_by(
                event_id=event.id, 
                phone_number=normalized_phone
            ).first()
            
            if existing_guest:
                return f"❌ {existing_guest.name} ({format_phone_display(normalized_phone)}) is already on the guest list."
            
            # Create new guest
            guest = Guest(
                event_id=event.id,
                name=name,
                phone_number=normalized_phone
            )
            guest.save()
            
            # Create or update contact
            contact = Contact.query.filter_by(
                planner_id=planner.id,
                phone_number=normalized_phone
            ).first()
            
            if contact:
                # Update existing contact name if different
                if contact.name != name:
                    contact.name = name
                    contact.save()
            else:
                # Create new contact
                contact = Contact(
                    planner_id=planner.id,
                    name=name,
                    phone_number=normalized_phone
                )
                contact.save()
            
            logger.info(f"Added guest {name} ({normalized_phone}) to event {event.id}")
            
            return self._show_guest_list_with_contacts(event, planner, [guest.name])
            
        except Exception as e:
            logger.error(f"Error adding guest to event: {e}")
            return "Sorry, something went wrong adding the guest. Please try again."
    
    def _handle_new_guest_original(self, planner, event, message: str) -> str:
        """Handle adding new guest with name and phone (original comma parsing)"""
        try:
            # Parse name and phone
            parts = message.split(',', 1)
            if len(parts) != 2:
                return """❌ Please include both name and phone number.

Format: Name, Phone Number
Example: John Doe, 123-456-7890

Try again:"""
            
            name = parts[0].strip()
            phone = parts[1].strip()
            
            if not name or not phone:
                return """❌ Please include both name and phone number.

Format: Name, Phone Number
Example: John Doe, 123-456-7890

Try again:"""
            
            return self._add_guest_to_event(planner, event, name, phone)
            
        except Exception as e:
            logger.error(f"Error adding new guest: {e}")
            return "Sorry, something went wrong adding that guest. Please try again."
    
    def _show_guest_list_with_contacts(self, event, planner, newly_added=None):
        """Show current guest list and contact options"""
        # Build guest list
        guests = event.guests
        guest_list = ""
        for guest in guests:
            guest_list += f"- {guest.name}\n"
        
        # Build contact list
        contacts = planner.contacts
        contact_list = ""
        for i, contact in enumerate(contacts, 1):
            contact_list += f"{i}. {contact.name} ({contact.phone_number})\n"
        
        # Build response
        if newly_added:
            added_text = f"✅ Added: {', '.join(newly_added)}\n\n"
        else:
            added_text = ""
        
        return f"""{added_text}Guest list:
{guest_list}
Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

Contacts:
{contact_list}
Add more guests, or reply 'done' when finished."""
    
    def _handle_done_command(self, event):
        """Handle 'done' command - transition to date collection"""
        if not event.guests:
            return "Please add at least one guest before continuing."
        
        # Transition both event and planner to date collection
        event.transition_to_stage('collecting_dates')
        event.planner.workflow_stage = 'collecting_dates'
        db.session.add(event.planner)
        db.session.commit()
        
        return """Great! Now let's set some dates.

When would you like to have your event?

Examples:
- 'Next Friday and Saturday'
- 'December 15-17'
- '8/1, 8/3, 8/5'"""
    
    def _handle_restart_command(self, planner):
        """Handle 'restart' command"""
        # Reset to guest collection with contacts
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
    
    def _handle_remove_contact_command(self, planner, event):
        """Handle 'remove contact' command"""
        contacts = planner.contacts
        if not contacts:
            return "You don't have any saved contacts to remove."
        
        # Set flag in event workflow data to track removal mode
        event.set_workflow_data('removing_contacts', True)
        db.session.commit()
        
        # Show contacts for removal
        contact_list = ""
        for i, contact in enumerate(contacts, 1):
            contact_list += f"{i}. {contact.name} ({contact.phone_number})\n"
        
        return f"""Which contacts would you like to remove?

{contact_list}
Reply with the number of your choice (e.g., 1,2) or say 'restart' to go back."""
    
    def _process_contact_removal(self, planner, event, message: str) -> str:
        """Process contact removal selection"""
        try:
            # Handle restart during removal
            if message.lower().strip() == 'restart':
                event.set_workflow_data('removing_contacts', False)
                db.session.commit()
                return self._handle_restart_command(planner)
            
            # Parse contact numbers
            contact_numbers = [int(x.strip()) for x in message.split(',')]
            contacts = planner.contacts
            
            # Validate contact numbers
            if any(num < 1 or num > len(contacts) for num in contact_numbers):
                return f"❌ Invalid contact numbers. Please select from 1-{len(contacts)}."
            
            # Remove selected contacts
            removed_contacts = []
            for num in sorted(contact_numbers, reverse=True):  # Remove from end to avoid index issues
                contact = contacts[num - 1]
                removed_contacts.append(f"{contact.name} ({contact.phone_number})")
                db.session.delete(contact)
            
            # Clear removal flag
            event.set_workflow_data('removing_contacts', False)
            db.session.commit()
            
            logger.info(f"Removed contacts: {removed_contacts}")
            
            # Show updated contact list
            remaining_contacts = planner.contacts
            if remaining_contacts:
                contact_list = ""
                for i, contact in enumerate(remaining_contacts, 1):
                    contact_list += f"{i}. {contact.name} ({contact.phone_number})\n"
                
                return f"""Removed:

{chr(10).join([f'- {contact}' for contact in removed_contacts])}

Who's coming?

Contacts:
{contact_list}
Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

Add one guest at a time.

💡 Commands:
- 'Remove contact'
- 'Restart'"""
            else:
                return f"""Removed:

{chr(10).join([f'- {contact}' for contact in removed_contacts])}

Who's coming?

Add guests as: Name, Phone
(E.g., John Doe, 123-456-7890)

Add one guest at a time.

💡 Commands:
- 'Remove contact'
- 'Restart'"""
            
        except (ValueError, IndexError):
            return "❌ Please use valid contact numbers (e.g., '1,3')."
    
    def _handle_reset_account_command(self, planner):
        """Handle 'reset account' command"""
        # Clear planner name and reset to name collection
        planner.name = None
        planner.workflow_stage = 'collecting_name'
        db.session.commit()
        
        return "🔄 Account reset\n\nWhat's your name?"
