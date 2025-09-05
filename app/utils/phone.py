import re
import phonenumbers
from phonenumbers import NumberParseException

def normalize_phone_number(phone: str) -> str:
    """
    Normalize phone number to 10-digit format for consistent storage.
    
    Args:
        phone: Phone number in various formats
        
    Returns:
        str: 10-digit phone number
        
    Raises:
        ValueError: If phone number is invalid
    """
    if not phone:
        raise ValueError("Phone number cannot be empty")
    
    # Remove all non-digits first
    digits = re.sub(r'\D', '', str(phone))
    
    # Handle US country code
    if len(digits) == 11 and digits.startswith('1'):
        digits = digits[1:]
    
    # Validate length
    if len(digits) != 10:
        raise ValueError(f"Invalid phone number: {phone}. Must be 10 digits after removing country code.")
    
    # Validate it's a real phone number format
    if not digits.startswith(('2', '3', '4', '5', '6', '7', '8', '9')):
        raise ValueError(f"Invalid phone number: {phone}. Must start with 2-9.")
    
    # Additional validation - area code can't start with 0 or 1
    if digits[0] in ('0', '1'):
        raise ValueError(f"Invalid phone number: {phone}. Area code cannot start with 0 or 1.")
    
    # Exchange code (digits 3-5) can't start with 0 or 1, except for test numbers (555)
    if digits[3] in ('0', '1') and not digits.startswith('555'):
        raise ValueError(f"Invalid phone number: {phone}. Exchange code cannot start with 0 or 1.")
    
    return digits

def format_phone_display(phone_number: str) -> str:
    """
    Format 10-digit phone number for display.
    
    Args:
        phone_number: 10-digit phone number
        
    Returns:
        str: Formatted phone number like (555) 123-4567
    """
    if len(phone_number) != 10:
        return phone_number
    
    return f"({phone_number[:3]}) {phone_number[3:6]}-{phone_number[6:]}"

def validate_phone_number(phone: str) -> bool:
    """
    Validate if phone number is valid.
    
    Args:
        phone: Phone number to validate
        
    Returns:
        bool: True if valid, False otherwise
    """
    try:
        normalize_phone_number(phone)
        return True
    except ValueError:
        return False
