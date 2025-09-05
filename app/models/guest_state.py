from datetime import datetime, timedelta
from app import db

class GuestState(db.Model):
    """Guest state model - represents temporary guest conversation states"""
    __tablename__ = 'guest_states'
    
    id = db.Column(db.Integer, primary_key=True)
    phone_number = db.Column(db.String(10), nullable=False, index=True)  # Normalized 10 digits
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    current_state = db.Column(db.String(50), nullable=False, default='awaiting_availability')
    state_data = db.Column(db.JSON, nullable=True, default=dict)  # Stores conversation context
    expires_at = db.Column(db.DateTime, nullable=False)  # 24 hours from creation
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    event = db.relationship('Event', backref='guest_states')
    
    def __repr__(self):
        return f'<GuestState {self.phone_number} - {self.current_state}>'
    
    def save(self):
        """Save the guest state to the database"""
        db.session.add(self)
        db.session.commit()
        return self
    
    def delete(self):
        """Delete the guest state from the database"""
        db.session.delete(self)
        db.session.commit()
    
    def is_expired(self):
        """Check if the guest state has expired"""
        return datetime.utcnow() > self.expires_at
    
    def extend_expiry(self, hours=24):
        """Extend the expiry time"""
        self.expires_at = datetime.utcnow() + timedelta(hours=hours)
        db.session.add(self)
    
    def get_state_data(self, key, default=None):
        """Get a value from state_data JSON"""
        if not self.state_data:
            return default
        return self.state_data.get(key, default)
    
    def set_state_data(self, key, value):
        """Set a value in state_data JSON"""
        if not self.state_data:
            self.state_data = {}
        self.state_data[key] = value
        # Mark the column as modified for SQLAlchemy to detect changes to JSON fields
        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(self, 'state_data')
        db.session.add(self)
    
    def update_state_data(self, data_dict):
        """Update multiple values in state_data"""
        if not self.state_data:
            self.state_data = {}
        self.state_data.update(data_dict)
        # Mark the column as modified for SQLAlchemy to detect changes to JSON fields
        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(self, 'state_data')
        db.session.add(self)
    
    def transition_to_state(self, new_state):
        """Transition to a new guest state"""
        self.current_state = new_state
        db.session.add(self)
    
    @classmethod
    def create_for_guest(cls, phone_number, event_id, state='awaiting_availability'):
        """Create a new guest state for availability collection"""
        # Clean up any existing expired states for this phone/event
        cls.cleanup_expired_states(phone_number, event_id)
        
        guest_state = cls(
            phone_number=phone_number,
            event_id=event_id,
            current_state=state,
            expires_at=datetime.utcnow() + timedelta(hours=24)
        )
        return guest_state.save()
    
    @classmethod
    def find_active_state(cls, phone_number):
        """Find active guest state for a phone number"""
        return cls.query.filter_by(phone_number=phone_number)\
                       .filter(cls.expires_at > datetime.utcnow())\
                       .first()
    
    @classmethod
    def cleanup_expired_states(cls, phone_number=None, event_id=None):
        """Clean up expired guest states"""
        query = cls.query.filter(cls.expires_at <= datetime.utcnow())
        
        if phone_number:
            query = query.filter_by(phone_number=phone_number)
        if event_id:
            query = query.filter_by(event_id=event_id)
        
        expired_states = query.all()
        for state in expired_states:
            db.session.delete(state)
        
        if expired_states:
            db.session.commit()
        
        return len(expired_states)
