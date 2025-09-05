from datetime import datetime
from app import db

class Contact(db.Model):
    """Contact model - represents saved contacts for planners"""
    __tablename__ = 'contacts'
    
    id = db.Column(db.Integer, primary_key=True)
    planner_id = db.Column(db.Integer, db.ForeignKey('planners.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    phone_number = db.Column(db.String(10), nullable=False, index=True)  # Normalized 10 digits
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    
    # Unique constraint on planner_id + phone_number
    __table_args__ = (
        db.UniqueConstraint('planner_id', 'phone_number', name='unique_planner_contact'),
    )
    
    def __repr__(self):
        return f'<Contact {self.name} ({self.phone_number})>'
    
    def save(self):
        """Save the contact to the database"""
        db.session.add(self)
        db.session.commit()
        return self
    
    def delete(self):
        """Delete the contact from the database"""
        db.session.delete(self)
        db.session.commit()
    
    @classmethod
    def find_by_planner_and_phone(cls, planner_id, phone_number):
        """Find contact by planner and phone number"""
        return cls.query.filter_by(
            planner_id=planner_id,
            phone_number=phone_number
        ).first()
    
    @classmethod
    def get_planner_contacts(cls, planner_id):
        """Get all contacts for a planner, ordered by name"""
        return cls.query.filter_by(planner_id=planner_id)\
                       .order_by(cls.name)\
                       .all()
    
    @classmethod
    def create_or_update(cls, planner_id, name, phone_number):
        """Create new contact or update existing one"""
        existing = cls.find_by_planner_and_phone(planner_id, phone_number)
        
        if existing:
            # Update name if different
            if existing.name != name:
                existing.name = name
                db.session.add(existing)
                db.session.commit()
            return existing
        else:
            # Create new contact
            contact = cls(
                planner_id=planner_id,
                name=name,
                phone_number=phone_number
            )
            return contact.save()
