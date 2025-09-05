from datetime import datetime
from app import db
import json

class Event(db.Model):
    """Event model - represents planned events"""
    __tablename__ = 'events'
    
    id = db.Column(db.Integer, primary_key=True)
    planner_id = db.Column(db.Integer, db.ForeignKey('planners.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False, default='My Event')
    workflow_stage = db.Column(db.String(50), nullable=False, default='collecting_guests')
    workflow_data = db.Column(db.JSON, nullable=True, default=dict)  # Stage-specific data
    status = db.Column(db.String(20), nullable=False, default='planning')  # planning/completed/cancelled
    invitations_sent = db.Column(db.Boolean, nullable=False, default=False)  # Track if final invitations sent
    previous_workflow_stage = db.Column(db.String(50), nullable=True)  # For add guest functionality
    selected_venue = db.Column(db.JSON, nullable=True)  # Chosen venue details
    venue_suggestions = db.Column(db.JSON, nullable=True)  # AI-generated venues
    notes = db.Column(db.Text, nullable=True)  # Formatted dates and other data
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    # Relationships
    guests = db.relationship('Guest', backref='event', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Event {self.title} (Stage: {self.workflow_stage})>'
    
    def save(self):
        """Save the event to the database"""
        db.session.add(self)
        db.session.commit()
        return self
    
    def delete(self):
        """Delete the event from the database"""
        db.session.delete(self)
        db.session.commit()
    
    def get_workflow_data(self, key, default=None):
        """Get a value from workflow_data JSON"""
        if not self.workflow_data:
            return default
        return self.workflow_data.get(key, default)
    
    def set_workflow_data(self, key, value):
        """Set a value in workflow_data JSON"""
        if not self.workflow_data:
            self.workflow_data = {}
        self.workflow_data[key] = value
        # Mark the column as modified for SQLAlchemy to detect changes
        from sqlalchemy.orm.attributes import flag_modified
        flag_modified(self, 'workflow_data')
        db.session.add(self)
    
    def update_workflow_data(self, data_dict):
        """Update multiple values in workflow_data"""
        if not self.workflow_data:
            self.workflow_data = {}
        self.workflow_data.update(data_dict)
        db.session.add(self)
    
    def transition_to_stage(self, new_stage, save_previous=True):
        """Transition to a new workflow stage"""
        if save_previous:
            self.previous_workflow_stage = self.workflow_stage
        self.workflow_stage = new_stage
        db.session.add(self)
