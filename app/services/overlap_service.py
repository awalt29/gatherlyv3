from datetime import datetime, time, timedelta, date
from typing import List, Dict, Tuple, Optional
from app.models import Availability, Guest, Event
from app.utils.date_formatter import DateTimeFormatter
import logging

logger = logging.getLogger(__name__)

class TimeSlot:
    """Represents a time slot with start and end times"""
    
    def __init__(self, date: date, start_time: Optional[time], end_time: Optional[time], all_day: bool = False):
        self.date = date
        self.start_time = start_time
        self.end_time = end_time
        self.all_day = all_day
        self.guests = []  # List of guest names available during this slot
        
    def __repr__(self):
        if self.all_day:
            return f"<TimeSlot {self.date} All Day ({len(self.guests)} guests)>"
        else:
            return f"<TimeSlot {self.date} {self.start_time}-{self.end_time} ({len(self.guests)} guests)>"
    
    def overlaps_with(self, other: 'TimeSlot') -> bool:
        """Check if this slot overlaps with another slot"""
        if self.date != other.date:
            return False
        
        # If either is all-day, they overlap
        if self.all_day or other.all_day:
            return True
        
        # Check time overlap
        if not (self.start_time and self.end_time and other.start_time and other.end_time):
            return True  # Assume overlap if missing time info
        
        return (self.start_time < other.end_time and self.end_time > other.start_time)
    
    def intersection_with(self, other: 'TimeSlot') -> Optional['TimeSlot']:
        """Find the intersection time slot with another slot"""
        if not self.overlaps_with(other):
            return None
        
        if self.date != other.date:
            return None
        
        # Handle all-day cases
        if self.all_day and other.all_day:
            # Both all-day, intersection is all-day
            intersection = TimeSlot(self.date, None, None, all_day=True)
        elif self.all_day:
            # Self is all-day, intersection is other's time
            intersection = TimeSlot(self.date, other.start_time, other.end_time, other.all_day)
        elif other.all_day:
            # Other is all-day, intersection is self's time
            intersection = TimeSlot(self.date, self.start_time, self.end_time, self.all_day)
        else:
            # Both have specific times
            start = max(self.start_time, other.start_time)
            end = min(self.end_time, other.end_time)
            
            if start >= end:
                return None
            
            intersection = TimeSlot(self.date, start, end, all_day=False)
        
        # Combine guest lists
        intersection.guests = list(set(self.guests + other.guests))
        return intersection
    
    def duration_hours(self) -> float:
        """Calculate duration in hours"""
        if self.all_day:
            return 16.0  # Assume 8am-12am for all-day
        elif self.start_time and self.end_time:
            start_datetime = datetime.combine(self.date, self.start_time)
            end_datetime = datetime.combine(self.date, self.end_time)
            
            # Handle overnight times
            if end_datetime < start_datetime:
                end_datetime += timedelta(days=1)
            
            duration = end_datetime - start_datetime
            return duration.total_seconds() / 3600
        else:
            return 0.0
    
    def format_time_display(self) -> str:
        """Format time for user-friendly display using shorthand format"""
        if self.all_day:
            return "All day"
        elif self.start_time and self.end_time:
            return DateTimeFormatter.format_time_range_short(self.start_time, self.end_time)
        elif self.start_time:
            time_str = DateTimeFormatter.format_time_short(self.start_time)
            return f"after {time_str}"
        else:
            return "Available"
    
    def format_date_display(self) -> str:
        """Format date for user-friendly display using shorthand format"""
        return DateTimeFormatter.format_date_short(self.date)

class OverlapResult:
    """Represents the result of overlap detection"""
    
    def __init__(self, time_slot: TimeSlot, guest_count: int, total_guests: int):
        self.time_slot = time_slot
        self.guest_count = guest_count
        self.total_guests = total_guests
        self.coverage_percentage = (guest_count / total_guests * 100) if total_guests > 0 else 0
        self.duration_hours = time_slot.duration_hours()
    
    def __repr__(self):
        return f"<OverlapResult {self.time_slot} {self.guest_count}/{self.total_guests} guests ({self.coverage_percentage:.1f}%)>"
    
    def score(self) -> float:
        """Calculate a score for ranking overlaps (higher is better)"""
        # Base score: coverage percentage
        score = self.coverage_percentage
        
        # Bonus for longer duration (up to 4 hours)
        duration_bonus = min(self.duration_hours * 5, 20)  # Max 20 point bonus
        
        # Bonus for all-day events
        all_day_bonus = 10 if self.time_slot.all_day else 0
        
        # Bonus for 100% coverage
        perfect_bonus = 25 if self.coverage_percentage == 100 else 0
        
        return score + duration_bonus + all_day_bonus + perfect_bonus

class OverlapService:
    """Service for detecting time overlaps in guest availability"""
    
    def find_overlaps(self, event: Event, minimum_guests: int = 2) -> List[OverlapResult]:
        """
        Find all time overlaps for an event.
        
        Args:
            event: Event to analyze
            minimum_guests: Minimum number of guests required for an overlap
            
        Returns:
            List of OverlapResult objects, sorted by score (best first)
        """
        try:
            # Get all availability records for the event
            availabilities = Availability.get_for_event(event.id)
            
            if not availabilities:
                logger.info(f"No availability records found for event {event.id}")
                return []
            
            # Convert to time slots
            time_slots = self._convert_to_time_slots(availabilities)
            
            if not time_slots:
                logger.info(f"No time slots generated for event {event.id}")
                return []
            
            # Find overlaps
            overlaps = self._find_all_overlaps(time_slots, minimum_guests)
            
            # Create results and sort by score
            total_guests = len(event.guests)
            results = [
                OverlapResult(overlap, len(overlap.guests), total_guests)
                for overlap in overlaps
            ]
            
            # Sort by score (highest first)
            results.sort(key=lambda r: r.score(), reverse=True)
            
            logger.info(f"Found {len(results)} overlaps for event {event.id}")
            return results
            
        except Exception as e:
            logger.error(f"Error finding overlaps for event {event.id}: {e}")
            return []
    
    def _convert_to_time_slots(self, availabilities: List[Availability]) -> List[TimeSlot]:
        """Convert availability records to time slots"""
        time_slots = []
        
        for avail in availabilities:
            slot = TimeSlot(
                date=avail.date,
                start_time=avail.start_time,
                end_time=avail.end_time,
                all_day=avail.all_day
            )
            slot.guests = [avail.guest.name]
            time_slots.append(slot)
        
        return time_slots
    
    def _find_all_overlaps(self, time_slots: List[TimeSlot], minimum_guests: int) -> List[TimeSlot]:
        """Find all overlapping time slots"""
        overlaps = []
        
        # Group slots by date for efficiency
        slots_by_date = {}
        for slot in time_slots:
            if slot.date not in slots_by_date:
                slots_by_date[slot.date] = []
            slots_by_date[slot.date].append(slot)
        
        # Find overlaps within each date
        for date, slots in slots_by_date.items():
            if len(slots) < minimum_guests:
                continue
            
            date_overlaps = self._find_overlaps_for_date(slots, minimum_guests)
            overlaps.extend(date_overlaps)
        
        return overlaps
    
    def _find_overlaps_for_date(self, slots: List[TimeSlot], minimum_guests: int) -> List[TimeSlot]:
        """Find overlaps for a specific date"""
        overlaps = []
        
        # Sort slots by start time for easier processing
        sorted_slots = sorted(slots, key=lambda s: (s.start_time or time.min) if not s.all_day else time.min)
        
        # Find pairwise intersections
        for i in range(len(sorted_slots)):
            for j in range(i + 1, len(sorted_slots)):
                slot1 = sorted_slots[i]
                slot2 = sorted_slots[j]
                
                intersection = slot1.intersection_with(slot2)
                if intersection and len(intersection.guests) >= minimum_guests:
                    # Check if this overlap already exists
                    existing_overlap = self._find_existing_overlap(overlaps, intersection)
                    if existing_overlap:
                        # Merge guests
                        existing_overlap.guests = list(set(existing_overlap.guests + intersection.guests))
                    else:
                        overlaps.append(intersection)
        
        # Find multi-way intersections
        overlaps = self._find_multi_way_intersections(sorted_slots, overlaps, minimum_guests)
        
        return overlaps
    
    def _find_existing_overlap(self, overlaps: List[TimeSlot], new_overlap: TimeSlot) -> Optional[TimeSlot]:
        """Find if an equivalent overlap already exists"""
        for overlap in overlaps:
            if (overlap.date == new_overlap.date and 
                overlap.start_time == new_overlap.start_time and 
                overlap.end_time == new_overlap.end_time and 
                overlap.all_day == new_overlap.all_day):
                return overlap
        return None
    
    def _find_multi_way_intersections(self, slots: List[TimeSlot], existing_overlaps: List[TimeSlot], minimum_guests: int) -> List[TimeSlot]:
        """Find intersections involving more than 2 guests"""
        # For Phase 4, we'll keep it simple and focus on pairwise intersections
        # This can be enhanced in later phases for complex multi-way intersections
        return existing_overlaps
    
    def get_best_overlap(self, event: Event) -> Optional[OverlapResult]:
        """Get the single best overlap for an event"""
        overlaps = self.find_overlaps(event)
        return overlaps[0] if overlaps else None
    
    def get_overlaps_summary(self, event: Event) -> Dict:
        """Get a summary of overlaps for display"""
        overlaps = self.find_overlaps(event)
        total_guests = len(event.guests)
        responded_guests = len([g for g in event.guests if g.availability_provided])
        
        return {
            'total_overlaps': len(overlaps),
            'best_overlap': overlaps[0] if overlaps else None,
            'all_overlaps': overlaps,
            'total_guests': total_guests,
            'responded_guests': responded_guests,
            'response_rate': (responded_guests / total_guests * 100) if total_guests > 0 else 0
        }
