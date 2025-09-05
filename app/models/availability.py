from datetime import datetime, time, timedelta
from app import db
from app.utils.date_formatter import DateTimeFormatter

class Availability(db.Model):
    """Availability model - represents guest availability time slots"""
    __tablename__ = 'availabilities'
    
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    guest_id = db.Column(db.Integer, db.ForeignKey('guests.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=True)  # Null for all-day
    end_time = db.Column(db.Time, nullable=True)    # Null for all-day
    all_day = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    event = db.relationship('Event', backref='availabilities')
    guest = db.relationship('Guest', backref='availabilities')
    
    # Unique constraint on guest + event + date (one availability per guest per date per event)
    __table_args__ = (
        db.UniqueConstraint('guest_id', 'event_id', 'date', name='unique_guest_event_date'),
    )
    
    def __repr__(self):
        if self.all_day:
            return f'<Availability {self.guest.name} - {self.date} (All day)>'
        else:
            return f'<Availability {self.guest.name} - {self.date} {self.start_time}-{self.end_time}>'
    
    def save(self):
        """Save the availability to the database"""
        db.session.add(self)
        db.session.commit()
        return self
    
    def delete(self):
        """Delete the availability from the database"""
        db.session.delete(self)
        db.session.commit()
    
    def format_time_display(self):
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
    
    def format_date_display(self):
        """Format date for user-friendly display using shorthand format"""
        return DateTimeFormatter.format_date_short(self.date)
    
    def format_availability_display(self):
        """Format complete availability for display using shorthand format"""
        return DateTimeFormatter.format_availability_display(
            self.date, self.start_time, self.end_time, self.all_day
        )
    
    def overlaps_with(self, other):
        """Check if this availability overlaps with another availability"""
        if self.date != other.date:
            return False
        
        # If either is all-day, they overlap
        if self.all_day or other.all_day:
            return True
        
        # Check time overlap
        if not (self.start_time and self.end_time and other.start_time and other.end_time):
            return True  # Assume overlap if missing time info
        
        return (self.start_time < other.end_time and self.end_time > other.start_time)
    
    def duration_hours(self):
        """Calculate duration in hours"""
        if self.all_day:
            return 16  # Assume 8am-12am for all-day
        elif self.start_time and self.end_time:
            start_datetime = datetime.combine(self.date, self.start_time)
            end_datetime = datetime.combine(self.date, self.end_time)
            
            # Handle overnight times
            if end_datetime < start_datetime:
                end_datetime += timedelta(days=1)
            
            duration = end_datetime - start_datetime
            return duration.total_seconds() / 3600
        else:
            return 0
    
    @classmethod
    def create_or_update(cls, guest_id, event_id, date, start_time=None, end_time=None, all_day=False):
        """Create or update availability for a guest on a specific date"""
        # Check for existing availability
        existing = cls.query.filter_by(
            guest_id=guest_id,
            event_id=event_id,
            date=date
        ).first()
        
        if existing:
            # Update existing
            existing.start_time = start_time
            existing.end_time = end_time
            existing.all_day = all_day
            db.session.add(existing)
            db.session.commit()
            return existing
        else:
            # Create new
            availability = cls(
                guest_id=guest_id,
                event_id=event_id,
                date=date,
                start_time=start_time,
                end_time=end_time,
                all_day=all_day
            )
            return availability.save()
    
    @classmethod
    def get_for_event(cls, event_id):
        """Get all availability records for an event"""
        return cls.query.filter_by(event_id=event_id)\
                       .join(cls.guest)\
                       .order_by(cls.date, cls.start_time)\
                       .all()
    
    @classmethod
    def get_for_guest_and_event(cls, guest_id, event_id):
        """Get availability records for a specific guest and event"""
        return cls.query.filter_by(guest_id=guest_id, event_id=event_id)\
                       .order_by(cls.date, cls.start_time)\
                       .all()
