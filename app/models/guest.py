from datetime import datetime
from app import db

class Guest(db.Model):
    """Guest model - represents event attendees"""
    __tablename__ = 'guests'
    
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    phone_number = db.Column(db.String(10), nullable=False, index=True)  # Normalized 10 digits
    availability_provided = db.Column(db.Boolean, nullable=False, default=False)
    preferences = db.Column(db.Text, nullable=True)  # Guest preferences
    preferences_provided = db.Column(db.Boolean, nullable=False, default=False)
    rsvp_status = db.Column(db.String(20), nullable=False, default='pending')  # pending/yes/no/maybe
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Guest {self.name} ({self.phone_number})>'
    
    def save(self):
        """Save the guest to the database"""
        db.session.add(self)
        db.session.commit()
        return self
    
    def delete(self):
        """Delete the guest from the database"""
        db.session.delete(self)
        db.session.commit()
    
    def mark_availability_provided(self, preferences=None):
        """Mark that this guest has provided their availability"""
        self.availability_provided = True
        if preferences:
            self.preferences = preferences
            self.preferences_provided = True
        db.session.add(self)
        db.session.commit()
    
    def set_rsvp_status(self, status):
        """Set RSVP status (yes/no/maybe)"""
        if status.lower() in ['yes', 'no', 'maybe']:
            self.rsvp_status = status.lower()
            db.session.add(self)
    
    @classmethod
    def find_by_phone_and_event(cls, phone_number, event_id):
        """Find guest by phone number and event"""
        return cls.query.filter_by(
            phone_number=phone_number,
            event_id=event_id
        ).first()
