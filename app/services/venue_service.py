from typing import List, Dict, Optional
import logging
from app.services.ai_service import AIService

logger = logging.getLogger(__name__)

class VenueService:
    """Service for providing curated venue suggestions based on activity and location"""
    
    def __init__(self):
        """Initialize with curated venue database and AI service"""
        self.ai_service = AIService()
        self.curated_venues = {
            'coffee': [
                {'name': 'Blue Bottle Coffee', 'description': 'Hip artisanal coffee', 'emoji': '☕'},
                {'name': 'Ritual Coffee', 'description': 'Local roaster favorite', 'emoji': '☕'},
                {'name': 'Four Barrel Coffee', 'description': 'Specialty coffee roaster', 'emoji': '☕'},
                {'name': 'Philz Coffee', 'description': 'Custom blended coffee', 'emoji': '☕'}
            ],
            'dinner': [
                {'name': 'The Local Bistro', 'description': 'Cozy neighborhood dining', 'emoji': '🍽️'},
                {'name': 'Corner Restaurant', 'description': 'American cuisine', 'emoji': '🍽️'},
                {'name': 'Family Kitchen', 'description': 'Casual family restaurant', 'emoji': '🍽️'},
                {'name': 'Neighborhood Grill', 'description': 'Classic grill favorites', 'emoji': '🍽️'}
            ],
            'drinks': [
                {'name': 'The Corner Bar', 'description': 'Neighborhood cocktail bar', 'emoji': '🍸'},
                {'name': 'Local Pub', 'description': 'Friendly local hangout', 'emoji': '🍺'},
                {'name': 'Wine Room', 'description': 'Curated wine selection', 'emoji': '🍷'},
                {'name': 'Cocktail Lounge', 'description': 'Craft cocktails', 'emoji': '🍹'}
            ],
            'lunch': [
                {'name': 'Sandwich Shop', 'description': 'Fresh made sandwiches', 'emoji': '🥪'},
                {'name': 'Salad Bar', 'description': 'Healthy salad options', 'emoji': '🥗'},
                {'name': 'Food Truck', 'description': 'Street food favorites', 'emoji': '🚚'},
                {'name': 'Casual Cafe', 'description': 'Light lunch and coffee', 'emoji': '🥙'}
            ],
            'brunch': [
                {'name': 'Brunch Spot', 'description': 'Weekend brunch favorites', 'emoji': '🥞'},
                {'name': 'Pancake House', 'description': 'Classic breakfast fare', 'emoji': '🥞'},
                {'name': 'Cafe Bistro', 'description': 'European-style brunch', 'emoji': '🍳'},
                {'name': 'Weekend Kitchen', 'description': 'Brunch and mimosas', 'emoji': '🥂'}
            ],
            'sushi': [
                {'name': 'Blue Ribbon Sushi', 'description': 'Fresh sushi and sashimi', 'emoji': '🍣'},
                {'name': 'Shuko', 'description': 'Modern Japanese cuisine', 'emoji': '🍣'},
                {'name': 'Momoya', 'description': 'Traditional sushi bar', 'emoji': '🍣'},
                {'name': 'Sushi Zen', 'description': 'Authentic Japanese experience', 'emoji': '🍣'}
            ],
            'pizza': [
                {'name': "Joe's Pizza", 'description': 'Classic NY slice', 'emoji': '🍕'},
                {'name': 'Corner Pizza', 'description': 'Neighborhood pizza joint', 'emoji': '🍕'},
                {'name': 'Artisan Pizza', 'description': 'Wood-fired pizza', 'emoji': '🍕'},
                {'name': 'Pizza Palace', 'description': 'Family-style pizza', 'emoji': '🍕'}
            ]
        }
    
    def get_venue_suggestions(self, activity: str, location: str = 'New York', exclude_previous: bool = False, previous_venues: List[Dict] = None) -> List[Dict]:
        """
        Get venue suggestions based on activity and location.
        
        Args:
            activity: The activity type (e.g., 'coffee', 'sushi in williamsburg')
            location: The location (e.g., 'williamsburg', 'downtown')
            exclude_previous: Whether to exclude previously suggested venues
            previous_venues: List of previously suggested venues to exclude
            
        Returns:
            List of venue dictionaries with name, description, emoji, and Google Maps link
        """
        try:
            # Try AI suggestions first
            if self.ai_service.is_enabled():
                ai_result = self.ai_service.get_venue_suggestions_with_ai(
                    activity, location, exclude_venues=previous_venues if exclude_previous else None
                )
                if ai_result and ai_result.get('success'):
                    ai_venues = ai_result.get('venues', [])
                    if ai_venues:
                        logger.info(f"AI generated {len(ai_venues)} venue suggestions for '{activity}' in '{location}'")
                        return ai_venues[:3]  # Limit to 3 for SMS
            
            # Fallback to curated suggestions
            logger.debug("Using curated fallback for venue suggestions")
            return self._get_curated_venue_suggestions(activity, location, exclude_previous, previous_venues)
            
        except Exception as e:
            logger.error(f"Error getting venue suggestions: {e}")
            return []
    
    def _get_curated_venue_suggestions(self, activity: str, location: str, exclude_previous: bool = False, previous_venues: List[Dict] = None) -> List[Dict]:
        """
        Get curated venue suggestions with exclusion logic.
        
        Args:
            activity: The activity type
            location: The location
            exclude_previous: Whether to exclude previous venues
            previous_venues: List of previously suggested venues
            
        Returns:
            List of venue dictionaries
        """
        # Normalize activity for matching
        activity_lower = activity.lower().strip()
        
        # Determine venue category
        venue_category = self._categorize_activity(activity_lower)
        
        if not venue_category:
            logger.info(f"No category found for activity: {activity}")
            return []
        
        # Get venues for category
        venues = self.curated_venues.get(venue_category, [])
        
        # Exclude previous venues if requested
        if exclude_previous and previous_venues:
            previous_names = {venue.get('name', '').lower() for venue in previous_venues}
            venues = [v for v in venues if v['name'].lower() not in previous_names]
        
        # Take first 3 venues for SMS display
        selected_venues = venues[:3]
        
        # Add Google Maps links and category
        for venue in selected_venues:
            venue['link'] = self._generate_maps_link(venue['name'], location)
            venue['category'] = venue_category
        
        logger.info(f"Generated {len(selected_venues)} curated venue suggestions for '{activity}' in '{location}'")
        return selected_venues
    
    def _categorize_activity(self, activity: str) -> Optional[str]:
        """
        Categorize an activity string into a venue type.
        
        Args:
            activity: Activity description (e.g., 'sushi', 'coffee meeting')
            
        Returns:
            Category string or None if no match
        """
        # Direct matches
        for category in self.curated_venues.keys():
            if category in activity:
                return category
        
        # Synonym matching
        synonyms = {
            'coffee': ['cafe', 'espresso', 'latte', 'cappuccino', 'coffee'],
            'drinks': ['bar', 'cocktails', 'beer', 'wine', 'happy hour', 'drinks'],
            'dinner': ['restaurant', 'dinner', 'eating', 'food', 'meal'],
            'lunch': ['lunch', 'sandwich', 'salad', 'quick bite'],
            'brunch': ['brunch', 'breakfast', 'pancakes', 'eggs'],
            'sushi': ['sushi', 'japanese', 'sashimi', 'roll'],
            'pizza': ['pizza', 'slice', 'italian']
        }
        
        for category, keywords in synonyms.items():
            if any(keyword in activity for keyword in keywords):
                return category
        
        # Default fallback
        return None
    
    def _generate_maps_link(self, venue_name: str, location: str) -> str:
        """
        Generate a Google Maps search link for a venue.
        
        Args:
            venue_name: Name of the venue
            location: Location/neighborhood
            
        Returns:
            Google Maps search URL
        """
        # Combine venue name and location for search
        search_query = f"{venue_name} {location}".replace(' ', '+')
        return f"https://www.google.com/maps/search/{search_query}"
    
    def format_venue_suggestions(self, venues: List[Dict], activity: str, location: str) -> str:
        """
        Format venue suggestions for SMS display according to requirements.
        
        Args:
            venues: List of venue dictionaries
            activity: Original activity request
            location: Location string
            
        Returns:
            Formatted SMS message with venue options
        """
        if not venues:
            return f"Sorry, I don't have suggestions for '{activity}' yet. Please enter a specific venue name."
        
        # Get emoji for header
        emoji = venues[0].get('emoji', '📍')
        
        # Build header - "Perfect! Looking for [activity] in [location]."
        header = f"{emoji} Perfect! Looking for {activity}"
        if location and location.lower() not in ['new york', 'ny', '']:
            header += f" in {location.lower()}"
        header += ".\n\nHere are some great options:"
        
        # Build venue list with proper formatting
        venue_list = ""
        for i, venue in enumerate(venues, 1):
            venue_name = venue['name']
            venue_description = venue['description']
            venue_link = venue.get('link', '')
            
            venue_list += f"\n{i}. {venue_name}\n{venue_link}\n- {venue_description}\n"
        
        # Build footer with options 4 and 5
        footer = """
Select an option (1,2,3) or select:
4. Generate a new list
5. Select a new activity"""
        
        return f"{header}{venue_list}{footer}"
    
    def get_venue_by_selection(self, venues: List[Dict], selection: int) -> Optional[Dict]:
        """
        Get a venue by numbered selection.
        
        Args:
            venues: List of venue dictionaries
            selection: 1-based selection number
            
        Returns:
            Selected venue dictionary or None
        """
        try:
            if 1 <= selection <= len(venues):
                return venues[selection - 1]
            return None
        except (IndexError, TypeError):
            return None
