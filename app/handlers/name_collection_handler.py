from app import db
import logging

logger = logging.getLogger(__name__)

class NameCollectionHandler:
    """Handler for collecting planner's name"""
    
    def handle_message(self, planner, message: str) -> str:
        """
        Handle name collection from new planners.
        
        Args:
            planner: Planner model instance
            message: User's message
            
        Returns:
            str: Response message
        """
        try:
            # Clean and validate name
            name = message.strip()
            
            if not name:
                return "Please tell me your name so I can get started!"
            
            if len(name) > 100:
                return "That name is a bit long. Could you give me a shorter version?"
            
            # Save name and transition to guest collection
            planner.name = name
            planner.workflow_stage = 'collecting_guests'
            db.session.add(planner)
            db.session.commit()
            
            logger.info(f"Planner {planner.phone_number} set name to: {name}")
            
            # Get or create active event
            event = planner.get_or_create_active_event()
            
            # Check if planner has saved contacts
            contacts = planner.contacts
            
            if contacts:
                # Returning user with saved contacts
                contact_list = ""
                for i, contact in enumerate(contacts, 1):
                    contact_list += f"{i}. {contact.name} ({contact.phone_number})\n"
                
                return f"""Great to meet you, {name}! 👋
Let's plan your event!

Who's coming?

Contacts:
{contact_list}
Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

Add one guest at a time.

💡 Commands:
- 'Remove contact'
- 'Restart'"""
            else:
                # New user - no saved contacts
                return f"""Great to meet you, {name}! 👋
Let's plan your event!

Who's coming?

Add guests as: Name, Phone
(E.g., John Doe, 123-456-7890)

Add one guest at a time.

💡 Commands:
- 'Remove contact'
- 'Restart'"""
                
        except Exception as e:
            logger.error(f"Error in name collection: {e}")
            return "Sorry, something went wrong. Please try again."
