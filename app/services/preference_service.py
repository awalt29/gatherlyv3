from typing import List, Dict, Optional
import logging
from app import db
from app.models.contact_preference import ContactPreference
from app.services.ai_service import AIService

logger = logging.getLogger(__name__)

class PreferenceService:
    """Service for managing contact preferences and learning"""
    
    def __init__(self):
        """Initialize preference service with AI service"""
        self.ai_service = AIService()
    
    def save_contact_preference(self, contact_id: int, event_id: int, preference_text: str, category: Optional[str] = None) -> ContactPreference:
        """
        Save a preference for a contact.
        
        Args:
            contact_id: Contact ID
            event_id: Event ID for context
            preference_text: Raw preference text
            category: Optional category (food, activity, location, time, other)
            
        Returns:
            Created ContactPreference instance
        """
        try:
            # If no category provided, try to extract it with AI
            if not category and self.ai_service.is_enabled():
                ai_result = self.ai_service.extract_preferences_with_ai(preference_text)
                if ai_result and ai_result.get('success'):
                    # Use the most prominent category from AI analysis
                    preferences = ai_result.get('preferences', {})
                    if preferences.get('food'):
                        category = 'food'
                    elif preferences.get('activity'):
                        category = 'activity'
                    elif preferences.get('location'):
                        category = 'location'
                    elif preferences.get('time'):
                        category = 'time'
                    else:
                        category = 'other'
            
            # Default category if still not determined
            if not category:
                category = 'other'
            
            # Create and save preference
            preference = ContactPreference(
                contact_id=contact_id,
                event_id=event_id,
                preference_text=preference_text.strip(),
                preference_category=category
            )
            
            preference.save()
            logger.info(f"Saved preference for contact {contact_id}: {category} - {preference_text[:50]}...")
            
            return preference
            
        except Exception as e:
            logger.error(f"Error saving preference: {e}")
            raise
    
    def get_contact_preferences(self, contact_id: int, limit: int = 5) -> List[ContactPreference]:
        """Get recent preferences for a contact"""
        return ContactPreference.get_contact_preferences(contact_id, limit)
    
    def get_preferences_by_category(self, contact_id: int, category: str, limit: int = 3) -> List[ContactPreference]:
        """Get preferences for a specific category"""
        return ContactPreference.get_preferences_by_category(contact_id, category, limit)
    
    def get_activity_suggestions_for_contact(self, contact_id: int, context: Optional[Dict] = None) -> List[str]:
        """
        Get activity suggestions based on contact's preferences.
        
        Args:
            contact_id: Contact ID
            context: Additional context (location, time, etc.)
            
        Returns:
            List of activity suggestions
        """
        try:
            # Get activity and food preferences
            activity_prefs = self.get_preferences_by_category(contact_id, 'activity', 3)
            food_prefs = self.get_preferences_by_category(contact_id, 'food', 3)
            
            suggestions = []
            
            # Extract activity suggestions from preferences
            for pref in activity_prefs:
                text = pref.preference_text.lower()
                if 'coffee' in text:
                    suggestions.append('coffee meeting')
                elif 'dinner' in text or 'restaurant' in text:
                    suggestions.append('dinner')
                elif 'drinks' in text or 'bar' in text:
                    suggestions.append('drinks')
                elif 'lunch' in text:
                    suggestions.append('lunch')
                elif 'outdoor' in text:
                    suggestions.append('outdoor activity')
            
            # Extract food-based activity suggestions
            for pref in food_prefs:
                text = pref.preference_text.lower()
                if 'sushi' in text or 'japanese' in text:
                    suggestions.append('sushi dinner')
                elif 'pizza' in text or 'italian' in text:
                    suggestions.append('pizza')
                elif 'vegetarian' in text or 'vegan' in text:
                    suggestions.append('vegetarian restaurant')
            
            # Remove duplicates and limit
            unique_suggestions = list(set(suggestions))[:3]
            
            return unique_suggestions
            
        except Exception as e:
            logger.error(f"Error getting activity suggestions for contact {contact_id}: {e}")
            return []
    
    def get_location_preferences_for_contact(self, contact_id: int) -> List[str]:
        """Get location preferences for a contact"""
        try:
            location_prefs = self.get_preferences_by_category(contact_id, 'location', 3)
            
            locations = []
            for pref in location_prefs:
                text = pref.preference_text.lower()
                # Extract common NYC neighborhoods
                neighborhoods = [
                    'williamsburg', 'tribeca', 'soho', 'chelsea', 'village',
                    'downtown', 'midtown', 'upper east side', 'upper west side',
                    'brooklyn', 'queens', 'manhattan'
                ]
                
                for neighborhood in neighborhoods:
                    if neighborhood in text and neighborhood not in locations:
                        locations.append(neighborhood.title())
            
            return locations[:3]
            
        except Exception as e:
            logger.error(f"Error getting location preferences for contact {contact_id}: {e}")
            return []
    
    def extract_preferences_from_availability_response(self, contact_id: int, event_id: int, response_text: str) -> Optional[ContactPreference]:
        """
        Extract and save preferences from a guest's availability response.
        
        Args:
            contact_id: Contact ID
            event_id: Event ID
            response_text: Guest's response text
            
        Returns:
            Created preference or None if no preferences found
        """
        try:
            # Look for preference indicators in the response
            response_lower = response_text.lower()
            
            # Simple keyword-based preference extraction
            preference_indicators = [
                'prefer', 'like', 'love', 'enjoy', 'favorite', 'hate', 'dislike',
                'vegetarian', 'vegan', 'allergic', 'gluten', 'dairy',
                'downtown', 'brooklyn', 'manhattan', 'outdoor', 'indoor',
                'quiet', 'lively', 'casual', 'fancy'
            ]
            
            has_preferences = any(indicator in response_lower for indicator in preference_indicators)
            
            if has_preferences:
                # Save the preference
                return self.save_contact_preference(
                    contact_id=contact_id,
                    event_id=event_id,
                    preference_text=response_text
                )
            
            return None
            
        except Exception as e:
            logger.error(f"Error extracting preferences from response: {e}")
            return None
    
    def format_preferences_summary(self, contact_id: int) -> str:
        """
        Format a summary of contact's preferences for display.
        
        Args:
            contact_id: Contact ID
            
        Returns:
            Formatted preference summary
        """
        try:
            preferences = self.get_contact_preferences(contact_id, 5)
            
            if not preferences:
                return "No preferences learned yet."
            
            # Group by category
            categories = {}
            for pref in preferences:
                category = pref.preference_category or 'other'
                if category not in categories:
                    categories[category] = []
                categories[category].append(pref.preference_text)
            
            # Format summary
            summary_parts = []
            for category, texts in categories.items():
                if category != 'other':
                    summary_parts.append(f"{category.title()}: {', '.join(texts[:2])}")
            
            if 'other' in categories:
                summary_parts.append(f"Other: {', '.join(categories['other'][:2])}")
            
            return "; ".join(summary_parts)
            
        except Exception as e:
            logger.error(f"Error formatting preferences summary: {e}")
            return "Error loading preferences."
