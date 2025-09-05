import os
import json
import logging
import hashlib
from typing import Optional, Dict, Any
from openai import OpenAI

logger = logging.getLogger(__name__)

class AIService:
    """Service for AI-powered parsing and suggestions with fallback handling"""
    
    def __init__(self):
        """Initialize AI service with OpenAI client"""
        self.api_key = os.getenv('OPENAI_API_KEY')
        self.client = None
        self.enabled = False
        self.cache = {}  # Simple in-memory cache
        
        if self.api_key:
            try:
                self.client = OpenAI(api_key=self.api_key)
                self.enabled = True
                logger.debug("AI service initialized with OpenAI")
            except Exception as e:
                logger.warning(f"Failed to initialize OpenAI client: {e}")
                self.enabled = False
        else:
            logger.info("AI service disabled - no OpenAI API key provided")
    
    def is_enabled(self) -> bool:
        """Check if AI service is available"""
        return self.enabled and self.client is not None
    
    def make_completion(self, prompt: str, max_tokens: int = 300, temperature: float = 0.1) -> Optional[str]:
        """
        Make a completion request to OpenAI with error handling.
        
        Args:
            prompt: The prompt to send to the AI
            max_tokens: Maximum tokens in response
            temperature: Randomness (0.0 = deterministic, 1.0 = creative)
            
        Returns:
            AI response text or None if failed
        """
        if not self.is_enabled():
            logger.debug("AI service not available, skipping completion")
            return None
        
        # Create cache key
        cache_key = hashlib.md5(f"{prompt}_{max_tokens}_{temperature}".encode()).hexdigest()
        
        # Check cache first
        if cache_key in self.cache:
            logger.debug("Using cached AI response")
            return self.cache[cache_key]
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o",
                messages=[
                    {
                        "role": "system", 
                        "content": "You are a helpful assistant that parses text and returns only valid JSON. Never include explanations or markdown formatting."
                    },
                    {"role": "user", "content": prompt}
                ],
                max_tokens=max_tokens,
                temperature=temperature,
                timeout=10.0  # 10 second timeout
            )
            
            result = response.choices[0].message.content.strip()
            logger.debug(f"AI completion successful: {len(result)} chars")
            
            # Cache the result (limit cache size to prevent memory issues)
            if len(self.cache) < 100:
                self.cache[cache_key] = result
            
            return result
            
        except Exception as e:
            logger.warning(f"AI completion failed: {e}")
            return None
    
    def parse_dates_with_ai(self, text: str, context: Optional[Dict] = None) -> Optional[Dict]:
        """
        Parse date expressions using AI.
        
        Args:
            text: Natural language date text
            context: Additional context (current date, etc.)
            
        Returns:
            Parsed date information or None if failed
        """
        if not self.is_enabled():
            return None
        
        from datetime import datetime, date
        today = date.today()
        
        prompt = f'''Parse dates from: "{text}"
Today is {today.strftime('%A, %B %d, %Y')}

Rules:
- Only return future dates (after today)
- For day names like "Friday", use the NEXT occurrence
- Be generous with parsing - try to find dates even if format is casual

Return valid JSON only:
{{"success": true, "dates": ["YYYY-MM-DD"], "dates_text": "description"}}

Examples for TODAY ({today.strftime('%A, %B %d, %Y')}):
- "Friday and Saturday" → {{"success": true, "dates": ["2025-09-05", "2025-09-06"], "dates_text": "Friday and Saturday, September 5-6"}}
- "Sunday" → {{"success": true, "dates": ["2025-09-07"], "dates_text": "Sunday, September 7"}}
- "next week" → {{"success": true, "dates": ["2025-09-08", "2025-09-09", "2025-09-10", "2025-09-11", "2025-09-12"], "dates_text": "Next week (September 8-12)"}}
- "Sept 6" → {{"success": true, "dates": ["2025-09-06"], "dates_text": "September 6"}}
- "9/6" → {{"success": true, "dates": ["2025-09-06"], "dates_text": "September 6"}}

Only return {{"success": false}} if truly impossible to parse.'''

        response = self.make_completion(prompt, 400)
        if response:
            try:
                result = json.loads(response)
                logger.debug(f"AI date parsing raw response for '{text}': {response}")
                return result
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON response from AI for '{text}': {response} (Error: {e})")
                return None
        else:
            logger.error(f"No response from AI for date parsing: '{text}'")
        
        return None
    
    def parse_datetime_with_ai(self, text: str) -> Optional[Dict]:
        """
        Parse date and time combinations using AI for manual time selection.
        
        Args:
            text: Natural language datetime text (e.g., "Friday at 6pm", "Saturday September 7th at 2:30pm")
            
        Returns:
            Parsed datetime information or None if failed
        """
        if not self.is_enabled():
            return None
        
        from datetime import datetime, date
        today = date.today()
        
        prompt = f'''Parse date and time from: "{text}"
Today is {today.strftime('%A, %B %d, %Y')}

Rules:
- Only return future dates (after today)
- For day names like "Friday", use the NEXT occurrence
- Extract both date AND time if provided
- If no time specified, assume all day
- Be generous with parsing - handle casual formats

Return valid JSON only:
{{"success": true, "date": "YYYY-MM-DD", "time": "HH:MM", "all_day": false, "display_text": "Fri, 9/6: 6pm"}}

OR for all-day events:
{{"success": true, "date": "YYYY-MM-DD", "all_day": true, "display_text": "Fri, 9/6"}}

Examples for TODAY ({today.strftime('%A, %B %d, %Y')}):
- "Friday at 6pm" → {{"success": true, "date": "2025-09-05", "time": "18:00", "all_day": false, "display_text": "Fri, 9/5: 6pm"}}
- "Saturday September 7th at 2:30pm" → {{"success": true, "date": "2025-09-07", "time": "14:30", "all_day": false, "display_text": "Sat, 9/7: 2:30pm"}}
- "Sunday" → {{"success": true, "date": "2025-09-07", "all_day": true, "display_text": "Sun, 9/7"}}
- "Tomorrow at 8pm" → {{"success": true, "date": "2025-09-04", "time": "20:00", "all_day": false, "display_text": "Thu, 9/4: 8pm"}}

Only return {{"success": false}} if truly impossible to parse.'''

        response = self.make_completion(prompt, 500)
        if response:
            try:
                result = json.loads(response)
                if result.get('success'):
                    logger.debug(f"AI successfully parsed datetime '{text}': {result}")
                    return result
                else:
                    logger.debug(f"AI could not parse datetime: '{text}'")
                    return None
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON response from AI for datetime '{text}': {response} (Error: {e})")
                return None
        else:
            logger.error(f"No response from AI for datetime parsing: '{text}'")
        
        return None
    
    def parse_availability_with_ai(self, text: str, event_dates: list, context: Optional[Dict] = None) -> Optional[Dict]:
        """
        Parse availability expressions using AI.
        
        Args:
            text: Natural language availability text
            event_dates: List of event dates in YYYY-MM-DD format
            context: Additional context
            
        Returns:
            Parsed availability information or None if failed
        """
        if not self.is_enabled():
            return None
        
        from datetime import datetime
        
        # Build date context for AI
        date_mappings = []
        for date_str in event_dates:
            try:
                date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                day_name = date_obj.strftime('%A')
                date_mappings.append(f"{day_name} = {date_str}")
            except ValueError:
                continue
        
        event_dates_context = f"Event dates: {', '.join(date_mappings)}"
        
        prompt = f'''Parse availability from: "{text}"
{event_dates_context}

CRITICAL: Focus ONLY on day names and times. Ignore emojis, extra words, and casual expressions.

IMPORTANT: Only include dates that are explicitly mentioned in the user's message.
- If user says "Friday after 2pm", only include Friday
- If user says "both days work", include all event dates
- If user says "weekend", include Saturday and Sunday only

IGNORE: Emojis (😬, 😊, 🎉, etc.), filler words, casual expressions, punctuation

Return ONLY valid JSON:
{{
    "success": true,
    "available_dates": [
        {{
            "date": "YYYY-MM-DD",
            "start_time": "HH:MM",
            "end_time": "HH:MM", 
            "all_day": false
        }}
    ]
}}

Time parsing rules:
- "7p" = 19:00 (7:00 PM)
- "7-11p" = 19:00-23:00 (7:00-11:00 PM)
- "Friday after 2pm" = Friday 14:00-23:59 (ONLY Friday)
- "Saturday afternoon" = Saturday 12:00-17:00 (ONLY Saturday)
- "both days work" = all event dates, all day
- "all day" = 00:00-23:59

Examples:
- "Friday 7-11p" → {{"success": true, "available_dates": [{{"date": "2024-12-13", "start_time": "19:00", "end_time": "23:00", "all_day": false}}]}}
- "Friday 😬" → {{"success": true, "available_dates": [{{"date": "2024-12-13", "start_time": "00:00", "end_time": "23:59", "all_day": true}}]}}
- "Saturday afternoon 🎉" → {{"success": true, "available_dates": [{{"date": "2024-12-14", "start_time": "12:00", "end_time": "17:00", "all_day": false}}]}}
- "Friday after 2pm" → {{"success": true, "available_dates": [{{"date": "2024-12-13", "start_time": "14:00", "end_time": "23:59", "all_day": false}}]}}

If unclear, return: {{"success": false}}'''

        response = self.make_completion(prompt, 500)
        if response:
            try:
                return json.loads(response)
            except json.JSONDecodeError as e:
                logger.warning(f"AI availability parsing returned invalid JSON: {e}")
                return None
        
        return None
    
    def get_venue_suggestions_with_ai(self, activity: str, location: str, exclude_venues: Optional[list] = None) -> Optional[Dict]:
        """
        Get venue suggestions using AI.
        
        Args:
            activity: Activity type (e.g., "sushi", "coffee meeting")
            location: Location (e.g., "williamsburg", "tribeca")
            exclude_venues: List of venues to exclude
            
        Returns:
            Venue suggestions or None if failed
        """
        if not self.is_enabled():
            return None
        
        exclude_text = ""
        if exclude_venues:
            venue_names = [v.get('name', '') for v in exclude_venues if v.get('name')]
            if venue_names:
                exclude_text = f"\\n🚫 DO NOT suggest: {', '.join(venue_names)}"
        
        prompt = f'''Suggest 3 real, popular venues for "{activity}" in {location}, NYC.{exclude_text}

Return ONLY valid JSON:
{{
    "success": true,
    "venues": [
        {{
            "name": "Real Venue Name",
            "description": "Brief description (15 words max)",
            "emoji": "🍣",
            "category": "sushi"
        }}
    ]
}}

Requirements:
- Only suggest REAL venues that are CURRENTLY OPEN and operating
- Verify venues are still in business (not permanently closed)
- Keep descriptions under 15 words
- Choose appropriate emoji for activity
- Use category that matches activity
- Focus on well-known, established venues

Examples:
- Sushi: {{"name": "Nobu", "description": "Upscale Japanese cuisine", "emoji": "🍣", "category": "sushi"}}
- Coffee: {{"name": "Blue Bottle Coffee", "description": "Artisanal coffee roaster", "emoji": "☕", "category": "coffee"}}

If you can't find 3 real, open venues, return: {{"success": false}}'''

        response = self.make_completion(prompt, 600)
        if response:
            try:
                result = json.loads(response)
                # Add working Google Maps search links
                if result.get('success') and result.get('venues'):
                    for venue in result['venues']:
                        # Create a proper Google Maps search URL with better formatting
                        venue_name = venue['name'].replace(' ', '+')
                        location_clean = location.replace(' ', '+')
                        venue['link'] = f"https://www.google.com/maps/search/{venue_name}+{location_clean}"
                return result
            except json.JSONDecodeError as e:
                logger.warning(f"AI venue suggestions returned invalid JSON: {e}")
                return None
        
        return None
    
    def extract_preferences_with_ai(self, text: str, context: Optional[Dict] = None) -> Optional[Dict]:
        """
        Extract preferences from guest response text.
        
        Args:
            text: Guest response text
            context: Additional context (event type, etc.)
            
        Returns:
            Extracted preferences or None if failed
        """
        if not self.is_enabled():
            return None
        
        prompt = f'''Extract preferences from guest response: "{text}"

Look for mentions of:
- Food preferences (vegetarian, allergies, cuisines)
- Activity preferences (indoor/outdoor, active/relaxed)
- Location preferences (neighborhoods, venues)
- Time preferences (morning/evening, weekday/weekend)
- Other constraints or preferences

Return ONLY valid JSON:
{{
    "success": true,
    "preferences": {{
        "food": ["vegetarian", "no seafood"],
        "activity": ["outdoor activities"],
        "location": ["downtown", "avoid midtown"],
        "time": ["evenings preferred"],
        "other": ["accessible venues"]
    }},
    "preference_text": "Clean summary of preferences"
}}

If no clear preferences found, return: {{"success": false}}

Examples:
- "I'm vegetarian and prefer downtown" → {{"success": true, "preferences": {{"food": ["vegetarian"], "location": ["downtown"]}}, "preference_text": "Vegetarian, prefers downtown"}}'''

        response = self.make_completion(prompt, 400)
        if response:
            try:
                return json.loads(response)
            except json.JSONDecodeError as e:
                logger.warning(f"AI preference extraction returned invalid JSON: {e}")
                return None
        
        return None
    
    def parse_guest_input_with_ai(self, text: str) -> Optional[Dict]:
        """
        Parse guest input (name and phone) using AI.
        
        Args:
            text: Natural language guest input
            
        Returns:
            Parsed guest information or None if failed
        """
        if not self.is_enabled():
            return None
        
        prompt = f'''Parse guest information from: "{text}"

Extract the name and phone number from the input.

Return ONLY valid JSON:
{{
    "success": true,
    "name": "Full Name",
    "phone": "phone number digits only"
}}

Rules:
- Extract any phone number format (555-123-4567, (555) 123-4567, 5551234567, etc.)
- Return phone as digits only (no formatting)
- Handle various separators: comma, dash, colon, pipe, slash, or just spaces
- Accept any name format (first only, last only, full name, titles, etc.)
- Ignore extra text like "friend from work" or "(work number)"

Examples:
- "John Doe, 555-123-4567" → {{"success": true, "name": "John Doe", "phone": "5551234567"}}
- "mike - 5551234567" → {{"success": true, "name": "mike", "phone": "5551234567"}}
- "Dr. Smith: (555) 123-4567" → {{"success": true, "name": "Dr. Smith", "phone": "5551234567"}}
- "555-123-4567 Jane" → {{"success": true, "name": "Jane", "phone": "5551234567"}}
- "Mary, 555.123.4567 (work)" → {{"success": true, "name": "Mary", "phone": "5551234567"}}

Only return {{"success": false}} if no name OR no phone found.'''

        response = self.make_completion(prompt, 300)
        if response:
            try:
                result = json.loads(response)
                logger.debug(f"AI guest parsing raw response for '{text}': {response}")
                return result
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON response from AI for guest parsing '{text}': {response} (Error: {e})")
                return None
        else:
            logger.error(f"No response from AI for guest parsing: '{text}'")
        
        return None
