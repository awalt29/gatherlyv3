from app import db
from app.models import Guest, Event
from app.services.sms_service import SMSService
import logging

logger = logging.getLogger(__name__)

class RSVPHandler:
    """Handler for processing RSVP responses to event invitations"""
    
    def __init__(self):
        self.sms_service = SMSService()
    
    def handle_rsvp(self, phone_number: str, message: str) -> str:
        """
        Handle RSVP response from a guest.
        
        Args:
            phone_number: Guest's phone number
            message: RSVP message (Yes/No/Maybe)
            
        Returns:
            str: Response message to guest
        """
        try:
            message_lower = message.lower().strip()
            
            # Find the most recent completed event for this guest
            guest = self._find_recent_guest(phone_number)
            if not guest:
                return None  # Not an RSVP, let normal routing handle it
            
            # Parse RSVP response
            rsvp_status = self._parse_rsvp_response(message_lower)
            if not rsvp_status:
                return None  # Not an RSVP, let normal routing handle it
            
            # Update guest RSVP status BEFORE notifying planner
            old_status = guest.rsvp_status
            guest.rsvp_status = rsvp_status
            db.session.add(guest)
            db.session.commit()
            
            logger.info(f"Guest {guest.name} ({phone_number}) RSVP updated: {old_status} → {rsvp_status}")
            
            # Notify planner (after status is updated)
            self._notify_planner(guest, rsvp_status)
            
            # Return confirmation to guest
            return self._format_rsvp_confirmation(guest, rsvp_status)
            
        except Exception as e:
            logger.error(f"Error handling RSVP from {phone_number}: {e}")
            return "Thanks for your response! I'll let the organizer know."
    
    def _find_recent_guest(self, phone_number: str) -> Guest:
        """Find the most recent guest record for this phone number from a completed event with invitations sent"""
        guest = Guest.query.join(Event)\
                          .filter(Guest.phone_number == phone_number)\
                          .filter(Event.status == 'completed')\
                          .filter(Event.invitations_sent == True)\
                          .order_by(Event.created_at.desc())\
                          .first()
        return guest
    
    def _parse_rsvp_response(self, message: str) -> str:
        """Parse message to determine RSVP status"""
        # Yes responses
        if any(word in message for word in ['yes', 'yeah', 'yep', 'sure', 'definitely', 'absolutely', 'count me in', 'i\'ll be there', 'ill be there']):
            return 'yes'
        
        # No responses  
        if any(word in message for word in ['no', 'nope', 'can\'t', 'cant', 'cannot', 'won\'t', 'wont', 'unable', 'sorry']):
            return 'no'
        
        # Maybe responses
        if any(word in message for word in ['maybe', 'perhaps', 'possibly', 'might', 'not sure', 'unsure', 'depends']):
            return 'maybe'
        
        # Exact matches for simple responses
        if message in ['y', 'n', 'm']:
            return {'y': 'yes', 'n': 'no', 'm': 'maybe'}[message]
        
        return None
    
    def _notify_planner(self, guest: Guest, rsvp_status: str):
        """Send RSVP notification to the event planner"""
        try:
            event = guest.event
            planner = event.planner
            
            # Refresh event to get updated guest statuses
            db.session.refresh(event)
            
            # Get response counts
            all_guests = event.guests
            total_guests = len(all_guests)
            responded_guests = [g for g in all_guests if g.rsvp_status != 'pending']
            responded_count = len(responded_guests)
            waiting_count = total_guests - responded_count
            
            # Create status message based on response
            if rsvp_status == 'yes':
                status_line = f"👍 {guest.name} is going!"
            elif rsvp_status == 'no':
                status_line = f"👎 {guest.name} can't make it."
            else:  # maybe
                status_line = f"🤔 {guest.name} might come."
            
            # Build notification message as per requirements
            notification_message = status_line
            
            if waiting_count > 0:
                notification_message += f"""

📊 {responded_count}/{total_guests} guests have responded
⏳ Waiting for {waiting_count} more guest{'s' if waiting_count != 1 else ''}"""
            else:
                notification_message += f"""

📊 All {total_guests} guests have responded!"""
            
            success = self.sms_service.send_sms(planner.phone_number, notification_message)
            if success:
                logger.info(f"RSVP notification sent to planner {planner.name} ({planner.phone_number})")
            else:
                logger.warning(f"Failed to send RSVP notification to planner {planner.phone_number}")
                
        except Exception as e:
            logger.error(f"Error notifying planner of RSVP: {e}")
    
    def _format_rsvp_confirmation(self, guest: Guest, rsvp_status: str) -> str:
        """Format confirmation message for the guest"""
        # Simple responses as per requirements
        status_responses = {
            'yes': "🎉 Great! You're confirmed for the event.",
            'no': "Thanks for letting us know you can't make it.",
            'maybe': "Thanks for your response. Hope you can make it!"
        }
        
        return status_responses.get(rsvp_status, "Thanks for your response!")

    @classmethod
    def is_potential_rsvp(cls, phone_number: str, message: str) -> bool:
        """Check if this message could be an RSVP response"""
        message_lower = message.lower().strip()
        
        # Check if this phone number has any recent invitations
        recent_guest = Guest.query.join(Event)\
                                 .filter(Guest.phone_number == phone_number)\
                                 .filter(Event.status == 'completed')\
                                 .filter(Event.invitations_sent == True)\
                                 .order_by(Event.created_at.desc())\
                                 .first()
        
        if not recent_guest:
            return False
        
        # Check if message looks like an RSVP
        rsvp_keywords = [
            'yes', 'yeah', 'yep', 'sure', 'definitely', 'absolutely',
            'no', 'nope', 'can\'t', 'cant', 'cannot', 'won\'t', 'wont',
            'maybe', 'perhaps', 'possibly', 'might', 'not sure', 'unsure',
            'y', 'n', 'm'
        ]
        
        return any(keyword in message_lower for keyword in rsvp_keywords)
