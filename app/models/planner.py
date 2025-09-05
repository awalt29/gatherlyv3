from datetime import datetime
from app import db

class Planner(db.Model):
    """Planner model - represents event organizers"""
    __tablename__ = 'planners'
    
    id = db.Column(db.Integer, primary_key=True)
    phone_number = db.Column(db.String(10), unique=True, nullable=False, index=True)  # Normalized 10 digits
    name = db.Column(db.String(100), nullable=True)
    workflow_stage = db.Column(db.String(50), nullable=False, default='collecting_name')
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    events = db.relationship('Event', backref='planner', lazy=True, cascade='all, delete-orphan')
    contacts = db.relationship('Contact', backref='planner', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Planner {self.name or "Unnamed"} ({self.phone_number})>'
    
    def save(self):
        """Save the planner to the database"""
        db.session.add(self)
        db.session.commit()
        return self
    
    def delete(self):
        """Delete the planner from the database"""
        db.session.delete(self)
        db.session.commit()
    
    def get_or_create_active_event(self):
        """Get the current active event or create a new one"""
        from app.models.event import Event  # Import here to avoid circular import
        
        active_event = Event.query.filter_by(
            planner_id=self.id,
            status='planning'
        ).first()
        
        if not active_event:
            active_event = Event(
                planner_id=self.id,
                title='My Event',
                workflow_stage='collecting_guests',
                status='planning'
            )
            active_event.save()
        
        return active_event
