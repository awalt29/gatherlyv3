from app import db
from datetime import datetime
from sqlalchemy import desc
import logging

logger = logging.getLogger(__name__)

class ContactPreference(db.Model):
    """Model for storing learned contact preferences"""
    __tablename__ = 'contact_preferences'
    
    id = db.Column(db.Integer, primary_key=True)
    contact_id = db.Column(db.Integer, db.ForeignKey('contacts.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('events.id'), nullable=False)
    preference_text = db.Column(db.Text, nullable=False)
    preference_category = db.Column(db.String(50))  # food, activity, location, time, other
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    contact = db.relationship('Contact', backref='preferences')
    event = db.relationship('Event', backref='contact_preferences')
    
    def __repr__(self):
        return f'<ContactPreference {self.contact_id}: {self.preference_text[:50]}...>'
    
    @classmethod
    def get_contact_preferences(cls, contact_id: int, limit: int = 5):
        """Get recent preferences for a contact"""
        return cls.query.filter_by(contact_id=contact_id)\
                      .order_by(desc(cls.created_at))\
                      .limit(limit).all()
    
    @classmethod
    def get_preferences_by_category(cls, contact_id: int, category: str, limit: int = 3):
        """Get preferences for a specific category"""
        return cls.query.filter_by(contact_id=contact_id, preference_category=category)\
                      .order_by(desc(cls.created_at))\
                      .limit(limit).all()
    
    @classmethod
    def cleanup_old_preferences(cls, contact_id: int, max_keep: int = 10):
        """Keep only the most recent preferences for a contact"""
        try:
            # Get preferences ordered by creation date (newest first)
            all_preferences = cls.query.filter_by(contact_id=contact_id)\
                                     .order_by(desc(cls.created_at)).all()
            
            # If we have more than max_keep, delete the oldest ones
            if len(all_preferences) > max_keep:
                to_delete = all_preferences[max_keep:]
                for pref in to_delete:
                    db.session.delete(pref)
                db.session.commit()
                logger.info(f"Cleaned up {len(to_delete)} old preferences for contact {contact_id}")
        
        except Exception as e:
            logger.error(f"Error cleaning up preferences for contact {contact_id}: {e}")
            db.session.rollback()
    
    def save(self):
        """Save preference and cleanup old ones"""
        try:
            db.session.add(self)
            db.session.commit()
            
            # Cleanup old preferences after saving
            self.cleanup_old_preferences(self.contact_id)
            
        except Exception as e:
            logger.error(f"Error saving preference: {e}")
            db.session.rollback()
            raise
