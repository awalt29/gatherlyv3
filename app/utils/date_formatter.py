"""
Centralized date and time formatting utility for Gatherly.
Implements shorthand formats as specified in requirements.
"""
from datetime import datetime, date, time
from typing import Optional


class DateTimeFormatter:
    """
    Utility class for consistent date and time formatting throughout the app.
    
    Implements shorthand formats based on requirements:
    - Dates: "Fri, 9/1" instead of "Friday, September 1"
    - Times: "12pm-6pm" instead of "12:00pm-6:00pm" (no trailing zeros)
    - Combined: "Fri, 9/1: 12pm-6pm"
    """
    
    @staticmethod
    def format_date_short(date_obj: date) -> str:
        """
        Format date in shorthand: "Fri, 9/1"
        
        Args:
            date_obj: Date object to format
            
        Returns:
            str: Formatted date string
        """
        if not isinstance(date_obj, date):
            raise ValueError("Expected date object")
        
        # Get abbreviated day name and numeric month/day
        day_abbr = date_obj.strftime('%a')  # Mon, Tue, Wed, etc.
        month = date_obj.month
        day = date_obj.day
        
        return f"{day_abbr}, {month}/{day}"
    
    @staticmethod
    def format_time_short(time_obj: time) -> str:
        """
        Format time in shorthand: "12pm" or "12:30pm" (no trailing zeros)
        
        Args:
            time_obj: Time object to format
            
        Returns:
            str: Formatted time string
        """
        if not isinstance(time_obj, time):
            raise ValueError("Expected time object")
        
        # Format with no trailing zeros for minutes
        if time_obj.minute == 0:
            return time_obj.strftime('%-I%p').lower()
        else:
            return time_obj.strftime('%-I:%M%p').lower()
    
    @staticmethod
    def format_time_range_short(start_time: time, end_time: time) -> str:
        """
        Format time range in shorthand: "12pm-6pm" or "2:30pm-6pm"
        
        Args:
            start_time: Start time object
            end_time: End time object
            
        Returns:
            str: Formatted time range string
        """
        start_str = DateTimeFormatter.format_time_short(start_time)
        end_str = DateTimeFormatter.format_time_short(end_time)
        return f"{start_str}-{end_str}"
    
    @staticmethod
    def format_datetime_short(date_obj: date, start_time: Optional[time] = None, 
                            end_time: Optional[time] = None, all_day: bool = False) -> str:
        """
        Format date and time in shorthand: "Fri, 9/1: 12pm-6pm"
        
        Args:
            date_obj: Date object
            start_time: Optional start time
            end_time: Optional end time  
            all_day: Whether this is an all-day event
            
        Returns:
            str: Formatted datetime string
        """
        date_str = DateTimeFormatter.format_date_short(date_obj)
        
        if all_day:
            return f"{date_str} (All day)"
        elif start_time and end_time:
            time_str = DateTimeFormatter.format_time_range_short(start_time, end_time)
            return f"{date_str}: {time_str}"
        elif start_time:
            time_str = DateTimeFormatter.format_time_short(start_time)
            return f"{date_str}: after {time_str}"
        else:
            return date_str
    
    @staticmethod
    def format_availability_display(date_obj: date, start_time: Optional[time] = None,
                                  end_time: Optional[time] = None, all_day: bool = False) -> str:
        """
        Format availability for guest confirmation and planner notifications.
        
        Args:
            date_obj: Date object
            start_time: Optional start time
            end_time: Optional end time
            all_day: Whether this is all-day availability
            
        Returns:
            str: Formatted availability string (e.g., "Fri, 9/1: 12pm-6pm")
        """
        return DateTimeFormatter.format_datetime_short(date_obj, start_time, end_time, all_day)
    
    @staticmethod
    def format_overlap_display(date_obj: date, start_time: time, end_time: time) -> str:
        """
        Format overlap time slot for planner selection.
        
        Args:
            date_obj: Date object
            start_time: Start time object
            end_time: End time object
            
        Returns:
            str: Formatted overlap display (e.g., "Fri, 9/1: 6pm-10pm")
        """
        return DateTimeFormatter.format_datetime_short(date_obj, start_time, end_time)
    
    @staticmethod
    def format_invitation_datetime(date_obj: date, start_time: Optional[time] = None,
                                 end_time: Optional[time] = None, display_text: Optional[str] = None) -> str:
        """
        Format datetime for event invitations.
        
        Args:
            date_obj: Date object
            start_time: Optional start time
            end_time: Optional end time
            display_text: Pre-formatted display text (takes precedence)
            
        Returns:
            str: Formatted datetime for invitations
        """
        if display_text:
            return display_text
        
        return DateTimeFormatter.format_datetime_short(date_obj, start_time, end_time)
    
    @staticmethod
    def parse_time_from_string(time_str: str) -> Optional[time]:
        """
        Parse time string in HH:MM or HH:MM:SS format to time object.
        
        Args:
            time_str: Time string to parse
            
        Returns:
            time: Parsed time object or None if invalid
        """
        if not time_str:
            return None
        
        try:
            # Handle both HH:MM and HH:MM:SS formats
            if ':' in time_str and len(time_str.split(':')) == 3:
                return datetime.strptime(time_str, '%H:%M:%S').time()
            else:
                return datetime.strptime(time_str, '%H:%M').time()
        except (ValueError, TypeError):
            return None
    
    @staticmethod
    def parse_date_from_string(date_str: str) -> Optional[date]:
        """
        Parse date string in YYYY-MM-DD format to date object.
        
        Args:
            date_str: Date string to parse
            
        Returns:
            date: Parsed date object or None if invalid
        """
        if not date_str:
            return None
        
        try:
            return datetime.strptime(date_str, '%Y-%m-%d').date()
        except (ValueError, TypeError):
            return None
