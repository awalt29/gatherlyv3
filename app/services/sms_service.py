import os
from twilio.rest import Client
from twilio.base.exceptions import TwilioException
import logging
import threading

logger = logging.getLogger(__name__)

class SMSService:
    """Service for sending SMS messages via Twilio"""
    
    def __init__(self):
        self.account_sid = os.environ.get('TWILIO_ACCOUNT_SID')
        self.auth_token = os.environ.get('TWILIO_AUTH_TOKEN')
        self.phone_number = os.environ.get('TWILIO_PHONE_NUMBER')
        
        if not all([self.account_sid, self.auth_token, self.phone_number]):
            logger.warning("Twilio credentials not configured - SMS sending will fail")
            self.client = None
        else:
            self.client = Client(self.account_sid, self.auth_token)
    
    def send_sms(self, to_number: str, message: str, async_send: bool = True) -> bool:
        """
        Send SMS message to a phone number.
        
        Args:
            to_number: 10-digit phone number
            message: Message content
            async_send: If True, send asynchronously (non-blocking)
            
        Returns:
            bool: True if queued successfully (async) or sent successfully (sync), False otherwise
        """
        if not self.client:
            logger.error("Twilio client not configured")
            return False
        
        if async_send:
            # Send asynchronously to avoid blocking
            thread = threading.Thread(target=self._send_sms_sync, args=(to_number, message))
            thread.daemon = True
            thread.start()
            return True
        else:
            return self._send_sms_sync(to_number, message)
    
    def _send_sms_sync(self, to_number: str, message: str) -> bool:
        """Internal method to send SMS synchronously"""
        try:
            # Format phone number for Twilio
            formatted_to = f"+1{to_number}"
            
            message = self.client.messages.create(
                body=message,
                from_=self.phone_number,
                to=formatted_to
            )
            
            logger.debug(f"SMS sent successfully to {formatted_to}. SID: {message.sid}")
            return True
            
        except TwilioException as e:
            logger.error(f"Twilio error sending SMS to {to_number}: {e}")
            return False
        except Exception as e:
            logger.error(f"Unexpected error sending SMS to {to_number}: {e}")
            return False
    
    def send_bulk_sms(self, recipients: list, message: str) -> dict:
        """
        Send SMS to multiple recipients.
        
        Args:
            recipients: List of phone numbers
            message: Message content
            
        Returns:
            dict: Results with success/failure counts
        """
        results = {
            'success': 0,
            'failed': 0,
            'failed_numbers': []
        }
        
        for phone_number in recipients:
            if self.send_sms(phone_number, message):
                results['success'] += 1
            else:
                results['failed'] += 1
                results['failed_numbers'].append(phone_number)
        
        return results
