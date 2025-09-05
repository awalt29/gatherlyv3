# SMS Event Planner - Incremental Implementation Guide

## 🎯 Overview

This guide breaks down the SMS Event Planner implementation into 6 manageable phases, each building on the previous one. **Complete each phase fully before moving to the next.**

## 📋 Pre-Implementation Checklist

- [ ] Read the complete REBUILD_GUIDE.md
- [ ] Set up development environment (Python 3.12, PostgreSQL, Twilio account)
- [ ] Install required dependencies from requirements.txt
- [ ] Configure environment variables (DATABASE_URL, TWILIO_*, OPENAI_API_KEY)
- [ ] Test basic Twilio SMS sending/receiving

---

## 🏗️ Phase 1: Core Infrastructure (Essential Foundation)

### Goal: Basic SMS routing without AI, simple state management

### Must Implement:
```python
# 1. Database Models (app/models/) - COMPLETE SCHEMA FROM REBUILD_GUIDE
class Planner:
    id: Integer
    phone_number: String (10 digits, normalized) 
    name: String
    created_at: DateTime

class Event:
    id: Integer
    planner_id: Integer → Planner
    title: String (optional, defaults to "My Event")
    workflow_stage: String
    workflow_data: JSON (stores stage-specific data)
    status: String (planning/completed/cancelled)
    previous_workflow_stage: String (for add guest functionality)
    selected_venue: JSON (stores chosen venue details)
    venue_suggestions: JSON (stores AI-generated venues)
    notes: Text (stores formatted dates and other data)
    created_at: DateTime

class Guest:
    id: Integer
    event_id: Integer → Event
    name: String
    phone_number: String (normalized)
    availability_provided: Boolean
    preferences: Text (for guest preferences)  
    preferences_provided: Boolean
    rsvp_status: String (pending/yes/no/maybe)
    created_at: DateTime

class Contact:
    id: Integer
    planner_id: Integer → Planner
    name: String
    phone_number: String (normalized)
    created_at: DateTime

# NOTE: GuestState, Availability, ContactPreference will be added in Phase 3+

# 2. Basic SMS Router (app/routes/sms.py)
def route_message(phone_number: str, message: str) -> str:
    normalized_phone = normalize_phone_number(phone_number)  # Remove to 10 digits
    
    # Get or create planner (no guest states yet)
    planner = get_or_create_planner(normalized_phone)
    
    # Route based on workflow_stage
    if planner.workflow_stage == 'collecting_name':
        return handle_name_collection(planner, message)
    elif planner.workflow_stage == 'collecting_guests':
        return handle_guest_collection(planner, message)
    # etc...

# 3. Phone Number Utilities
def normalize_phone_number(phone: str) -> str:
    digits = re.sub(r'\D', '', phone)
    if len(digits) == 11 and digits.startswith('1'):
        digits = digits[1:]
    if len(digits) != 10:
        raise ValueError(f"Invalid phone number: {phone}")
    return digits
```

### Test Phase 1:
1. Send SMS to app → Gets welcome message
2. Respond with name → Transitions to guest collection  
3. Add guest → Guest saved to database
4. Verify phone number normalization works
5. Check database records are created correctly

### Success Criteria:
- [ ] SMS routing works for basic messages
- [ ] Database models create/save correctly
- [ ] Phone number normalization handles various formats
- [ ] Basic workflow transitions (name → guests)
- [ ] No crashes on simple input

---

## 📱 Phase 2: Complete Planner Workflow (No AI)

### Goal: Full planner journey with simple parsing

### Must Implement:
```python
# Handlers (app/handlers/)
class NameCollectionHandler:
    def handle_message(self, planner, message):
        planner.name = message.strip()
        planner.workflow_stage = 'collecting_guests'
        return "Great! Now who's coming? Add: Name, Phone"

class GuestCollectionHandler:
    def handle_message(self, planner, message):
        if message.lower() == 'done':
            return transition_to_dates()
        else:
            return parse_and_add_guest()  # Simple regex: "Name, Phone"

class DateCollectionHandler:
    def handle_message(self, planner, message):
        # SIMPLE PARSING ONLY - no AI yet
        dates = simple_date_parse(message)  # "Saturday" → next Saturday
        if dates:
            event.dates = dates
            return show_confirmation_menu()

class ConfirmationHandler:
    def handle_message(self, planner, message):
        if message == '1':
            return "Availability requests sent!"
        elif message == '2':
            return "What activity? (e.g. dinner, coffee)"
        elif message == '3':
            return "Edit menu options..."

# Simple Date Parsing (no AI)
def simple_date_parse(text: str) -> List[str]:
    text_lower = text.lower()
    today = datetime.now()
    
    if 'saturday' in text_lower:
        next_saturday = today + timedelta(days=(5-today.weekday())%7)
        return [next_saturday.strftime('%Y-%m-%d')]
    elif 'sunday' in text_lower:
        next_sunday = today + timedelta(days=(6-today.weekday())%7)  
        return [next_sunday.strftime('%Y-%m-%d')]
    # Add more simple patterns...
```

### Test Phase 2:
1. Complete flow: Name → Guests → Dates → Confirmation
2. Test "done" command in guest collection
3. Test date parsing for common words ("Saturday", "Sunday")
4. Test confirmation menu options (1, 2, 3)
5. Verify all data saves correctly

### Success Criteria:
- [ ] Complete planner workflow without crashes
- [ ] Simple date parsing works for basic inputs
- [ ] Guest collection handles "done" command
- [ ] Confirmation menu responds correctly
- [ ] All workflow transitions work smoothly
- [ ] Database maintains data integrity

---

## 🤖 Phase 3: Guest States & Availability Collection  

### Goal: Guest availability system with simple parsing

### Must Implement:
```python
# New Models - COMPLETE SCHEMA FROM REBUILD_GUIDE
class GuestState:
    id: Integer
    phone_number: String (normalized)
    event_id: Integer → Event
    current_state: String
    state_data: JSON (stores conversation context)
    expires_at: DateTime (24 hours from creation)
    created_at: DateTime

class Availability:
    id: Integer
    event_id: Integer → Event
    guest_id: Integer → Guest
    date: Date
    start_time: Time
    end_time: Time
    all_day: Boolean
    created_at: DateTime

# Updated SMS Router
def route_message(phone_number: str, message: str) -> str:
    normalized_phone = normalize_phone_number(phone_number)
    
    # Check for guest state FIRST
    guest_state = GuestState.query.filter_by(phone_number=normalized_phone).first()
    if guest_state and not guest_state.is_expired():
        return handle_guest_message(guest_state, message)
    
    # Otherwise handle as planner...

# Guest Availability Handler  
class GuestAvailabilityHandler:
    def handle_message(self, guest_state, message):
        # Simple availability parsing (no AI initially)
        availability_data = simple_parse_availability(message)
        if availability_data:
            save_guest_availability(guest_state, availability_data)
            notify_planner_of_response(guest_state.event)
            cleanup_guest_state(guest_state)
            return "✅ Thanks! Your availability has been sent to the planner."

# Simple Availability Parsing
def simple_parse_availability(message: str) -> Dict:
    message_lower = message.lower()
    
    if 'all day' in message_lower:
        return {'all_day': True}
    elif 'afternoon' in message_lower:
        return {'start_time': '12:00', 'end_time': '18:00'}
    elif 'evening' in message_lower:  
        return {'start_time': '18:00', 'end_time': '23:00'}
    # Add more simple patterns...

# Availability Request Sender
def send_availability_requests(event):
    for guest in event.guests:
        create_guest_state(guest.phone_number, event.id)
        send_sms(guest.phone_number, f"""
📅 You're invited to plan an event!
Date: {format_dates(event.dates)}
Planner: {event.planner.name}

When are you available? Reply with:
- "All day"  
- "Afternoon"
- "Evening"
- "Busy" if unavailable
""")
```

### Test Phase 3:
1. Send availability requests to guests
2. Guest responds with simple availability → Gets confirmation
3. Planner gets notified of response
4. Guest state expires and cleans up
5. Test with multiple guests

### Success Criteria:
- [ ] Availability requests sent correctly
- [ ] Guest states created and managed properly
- [ ] Simple availability parsing works
- [ ] Guest state cleanup after responses
- [ ] Planner notifications work
- [ ] Multiple guest coordination functions

---

## ⚖️ Phase 4: Overlap Detection & Time Selection

### Goal: Calculate meeting times from guest availability

### Must Implement:
```python
class AvailabilityService:
    def calculate_availability_overlaps(self, event_id: int) -> List[Dict]:
        # Get all availability records
        availabilities = Availability.query.filter_by(event_id=event_id).all()
        
        # Group by date
        date_groups = {}
        for avail in availabilities:
            date_key = avail.date.isoformat()
            if date_key not in date_groups:
                date_groups[date_key] = []
            date_groups[date_key].append({
                'guest_name': avail.guest.name,
                'start_time': avail.start_time,
                'end_time': avail.end_time,
                'all_day': avail.all_day
            })
        
        # Calculate overlaps for each date
        overlaps = []
        for date_str, guests in date_groups.items():
            if len(guests) >= 2:  # At least 2 guests
                overlap = self._calculate_time_overlap(guests)
                if overlap:
                    overlap['date'] = datetime.strptime(date_str, '%Y-%m-%d').date()
                    overlap['available_guests'] = [g['guest_name'] for g in guests]
                    overlaps.append(overlap)
        
        return sorted(overlaps, key=lambda x: len(x['available_guests']), reverse=True)
    
    def _calculate_time_overlap(self, guests: List[Dict]) -> Dict:
        # Simple overlap: if any guest is all_day, return all day
        if any(g['all_day'] for g in guests):
            return {'start_time': '08:00', 'end_time': '23:59', 'all_day': True}
        
        # Find latest start time and earliest end time
        latest_start = max(g['start_time'] for g in guests if g['start_time'])
        earliest_end = min(g['end_time'] for g in guests if g['end_time'])
        
        if latest_start < earliest_end:
            return {'start_time': latest_start, 'end_time': earliest_end, 'all_day': False}
        
        return None

# Time Selection Handler
class TimeSelectionHandler:
    def handle_message(self, event, message):
        overlaps = self.availability_service.calculate_availability_overlaps(event.id)
        
        if message == '1' and overlaps:  # View overlaps
            return self._format_overlap_options(overlaps)
        
        # Handle selection (1, 2, 3, etc.)
        try:
            selection = int(message) - 1
            if 0 <= selection < len(overlaps):
                selected_overlap = overlaps[selection]
                event.selected_time = selected_overlap
                event.workflow_stage = 'collecting_activity'
                return "Great! Now what activity? (e.g., dinner, coffee, drinks)"
        except ValueError:
            return "Please select a valid option number."

def _format_overlap_options(self, overlaps):
    msg = "🕒 Available times:\n\n"
    for i, overlap in enumerate(overlaps, 1):
        date_str = overlap['date'].strftime('%a, %m/%d')
        if overlap['all_day']:
            time_str = "All day"
        else:
            time_str = f"{overlap['start_time']}-{overlap['end_time']}"
        guests = ', '.join(overlap['available_guests'])
        msg += f"{i}. {date_str}: {time_str}\n   Available: {guests}\n\n"
    msg += "Reply with the number of your preferred time."
    return msg
```

### Test Phase 4:
1. Multiple guests provide availability
2. Calculate overlaps correctly  
3. Show overlap options to planner
4. Planner selects time → Transitions to activity
5. Verify overlap algorithm with edge cases

### Success Criteria:
- [ ] Overlap calculation finds valid meeting times
- [ ] Handles all-day vs specific time availability
- [ ] Shows formatted overlap options to planner
- [ ] Time selection saves correctly
- [ ] Workflow transitions to next stage
- [ ] Works with 2+ guests providing availability

---

## 🏢 Phase 5: Activity & Venue Selection

### Goal: Venue suggestions without AI initially

### Must Implement:
```python
class ActivityCollectionHandler:
    def handle_message(self, event, message):
        # Parse activity and location from message
        activity_info = self._parse_activity(message)
        
        event.activity = activity_info['activity']
        event.location = activity_info.get('location', 'New York')
        event.workflow_stage = 'selecting_venue'
        
        # Get venue suggestions
        venues = self.venue_service.get_venue_suggestions(
            event.activity, event.location
        )
        
        if venues:
            event.venue_suggestions = venues
            return self._format_venue_options(venues)
        else:
            return "What venue would you like? Please enter a specific venue name."
    
    def _parse_activity(self, message):
        # Simple parsing initially  
        message_lower = message.lower()
        
        if 'in ' in message_lower:
            parts = message_lower.split(' in ', 1)
            return {
                'activity': parts[0].strip(),
                'location': parts[1].strip()
            }
        else:
            return {'activity': message.strip()}

class VenueService:
    def get_venue_suggestions(self, activity: str, location: str) -> List[Dict]:
        # Start with curated suggestions (no AI)
        curated_venues = {
            'coffee': [
                {'name': 'Blue Bottle Coffee', 'description': 'Hip artisanal coffee'},
                {'name': 'Stumptown Coffee', 'description': 'Portland-based specialty coffee'},
                {'name': 'Joe Coffee', 'description': 'NYC coffee roaster'}
            ],
            'dinner': [
                {'name': 'The Local Bistro', 'description': 'Cozy neighborhood dining'},
                {'name': 'Corner Restaurant', 'description': 'American cuisine'},
                {'name': 'Family Kitchen', 'description': 'Casual family restaurant'}
            ],
            'drinks': [
                {'name': 'The Corner Bar', 'description': 'Neighborhood cocktail bar'},
                {'name': 'Local Pub', 'description': 'Friendly local hangout'},
                {'name': 'Wine Room', 'description': 'Curated wine selection'}
            ]
        }
        
        activity_lower = activity.lower()
        venue_type = 'dinner'  # default
        
        for key in curated_venues.keys():
            if key in activity_lower:
                venue_type = key
                break
        
        venues = curated_venues.get(venue_type, curated_venues['dinner'])
        
        # Add Google Maps links
        for venue in venues:
            search_query = f"{venue['name']} {location}".replace(' ', '+')
            venue['link'] = f"https://www.google.com/maps/search/{search_query}"
        
        return venues

class VenueSelectionHandler:
    def handle_message(self, event, message):
        venues = event.venue_suggestions or []
        
        try:
            selection = int(message)
            if 1 <= selection <= len(venues):
                selected_venue = venues[selection - 1]
                event.venue = selected_venue['name']
                event.venue_link = selected_venue['link']
                event.workflow_stage = 'final_confirmation'
                return self._format_final_confirmation(event)
        except ValueError:
            pass
        
        # Handle manual venue entry
        event.venue = message.strip()
        event.workflow_stage = 'final_confirmation'  
        return self._format_final_confirmation(event)
```

### Test Phase 5:
1. Enter activity → Gets venue suggestions
2. Select venue by number → Transitions to final confirmation
3. Test manual venue entry
4. Verify Google Maps links generated correctly
5. Test different activity types

### Success Criteria:
- [ ] Activity parsing extracts activity and location
- [ ] Venue suggestions show for different activities
- [ ] Venue selection by number works
- [ ] Manual venue entry accepted
- [ ] Google Maps links generated correctly
- [ ] Workflow transitions to final confirmation

---

## 🚀 Phase 6: AI Enhancement & Advanced Features  

### Goal: Add AI parsing, preference learning, advanced commands

### Must Implement:
```python
# Enhanced Date Parsing with AI
class DateCollectionHandler:
    def _parse_date_input(self, text: str) -> dict:
        # Try AI first
        ai_result = self._ai_parse_dates(text)
        if ai_result and ai_result.get('success'):
            return ai_result
        
        # Fallback to regex
        return self._simple_parse_dates(text)
    
    def _ai_parse_dates(self, text: str) -> dict:
        prompt = f"""Parse dates from: "{text}"
        Today is {datetime.now().strftime('%A, %B %d, %Y')}
        
        Return ONLY JSON:
        {{"success": true, "dates": ["YYYY-MM-DD"], "dates_text": "readable description"}}
        
        Examples:
        "Friday and Saturday" → {{"success": true, "dates": ["2025-09-05", "2025-09-06"], "dates_text": "Friday and Saturday, September 5-6"}}
        """
        
        response = self.ai_service.make_completion(prompt, 300)
        if response:
            try:
                return json.loads(response)
            except json.JSONDecodeError:
                return None
        return None

# Enhanced Guest Availability with AI
class GuestAvailabilityHandler:
    def _parse_availability_input(self, message: str, context: dict) -> dict:
        # Try AI first  
        ai_result = self._ai_parse_availability(message, context)
        if ai_result and ai_result.get('success'):
            return ai_result
            
        # Fallback to simple parsing
        return self._simple_parse_availability(message)
    
    def _ai_parse_availability(self, message: str, context: dict) -> dict:
        event_dates_context = ""
        if context.get('event_dates'):
            # Build date context for AI
            date_mappings = []
            for date_str in context['event_dates']:
                date_obj = datetime.strptime(date_str, '%Y-%m-%d')
                day_name = date_obj.strftime('%A')
                date_mappings.append(f"{day_name} = {date_str}")
            event_dates_context = f"Event dates: {', '.join(date_mappings)}"
        
        prompt = f"""Parse availability from: "{message}"
        {event_dates_context}
        
        Return JSON:
        {{"success": true, "available_dates": [{{"date": "YYYY-MM-DD", "start_time": "HH:MM", "end_time": "HH:MM", "all_day": false}}]}}
        
        Time patterns:
        - "7p" = 7:00pm (19:00)
        - "7-11p" = 7:00pm-11:00pm (19:00-23:00)
        - "Friday after 2pm" = Friday 2:00pm-11:59pm (14:00-23:59)
        """
        
        response = self.ai_service.make_completion(prompt, 300)
        # Parse and return result...

# AI Venue Suggestions
class VenueService:
    def get_venue_suggestions(self, activity: str, location: str, exclude_previous: bool = False, previous_venues: List[Dict] = None) -> List[Dict]:
        # Try AI first
        ai_result = self._get_ai_venue_suggestions(activity, location, exclude_previous, previous_venues)
        if ai_result.get('success') and ai_result.get('venues'):
            return ai_result['venues']
        
        # Fallback to curated
        return self._get_curated_venue_suggestions(activity, location)
    
    def _get_ai_venue_suggestions(self, activity: str, location: str, exclude_previous: bool = False, previous_venues: List[Dict] = None) -> Dict:
        exclude_text = ""
        if exclude_previous and previous_venues:
            venue_names = [v.get('name', '') for v in previous_venues]
            exclude_text = f"\n🚫 DO NOT suggest: {', '.join(venue_names)}"
        
        prompt = f"""Suggest 3 real venues for "{activity}" in {location}.{exclude_text}
        
        Return JSON:
        {{
            "success": true,
            "venues": [
                {{
                    "name": "Real Venue Name",
                    "description": "Brief description (15 words max)",
                    "link": "https://www.google.com/maps/search/?api=1&query=VenueName+{location}"
                }}
            ]
        }}"""
        
        response = self.ai_service.make_completion(prompt, 500)
        # Parse and return result...

# Global Commands
def handle_global_commands(self, message: str, planner: Planner) -> Optional[str]:
    message_lower = message.lower().strip()
    
    if message_lower in ['restart', 'reset']:
        return self._handle_restart_command(planner)
    elif message_lower == 'add guest':
        return self._handle_add_guest_command(planner)
    elif message_lower == 'remind':
        return self._handle_remind_command(planner)
    
    return None

# Contact Preference System (New) - COMPLETE SCHEMA FROM REBUILD_GUIDE
class ContactPreference:
    id: Integer
    contact_id: Integer → Contact
    event_id: Integer → Event
    preference_text: Text
    created_at: DateTime

class PreferenceService:
    def save_contact_preference(self, contact_id: int, event_id: int, preference_text: str):
        preference = ContactPreference(
            contact_id=contact_id,
            event_id=event_id,
            preference_text=preference_text
        )
        preference.save()
        
        # Cleanup old preferences (keep max 10)
        self.cleanup_old_preferences(contact_id)
    
    def get_contact_preferences(self, contact_id: int, limit: int = 5) -> List[ContactPreference]:
        return ContactPreference.query.filter_by(contact_id=contact_id)\
            .order_by(ContactPreference.created_at.desc())\
            .limit(limit).all()
```

### Test Phase 6:
1. Test AI date parsing vs regex fallback
2. Test AI venue suggestions vs curated fallback  
3. Test complex availability parsing ("Friday 7-11p, Saturday afternoon")
4. Test global commands (restart, add guest, remind)
5. Test preference learning system
6. Test venue exclusion logic ("new list" command)

### Success Criteria:
- [ ] AI parsing works with proper fallbacks
- [ ] Complex time parsing handles edge cases  
- [ ] Venue suggestions exclude previous venues
- [ ] Global commands work from any workflow stage
- [ ] Preference system saves and suggests correctly
- [ ] All features work together seamlessly

---

## 🧪 Integration Testing Checklist

After completing all phases, test these complete user journeys:

### Full Planner Journey:
1. **New planner** texts app → Welcome → Name → Guests → Dates → Confirmation → Activity → Venue → Final confirmation
2. **Returning planner** with saved contacts → Quick guest selection → Complete flow
3. **Error recovery** → Invalid input → Graceful error messages → Continue flow
4. **Global commands** → "restart" mid-flow → Returns to beginning
5. **Add guest** → Mid-flow addition → Availability requests sent → Continue

### Full Guest Journey:
1. **Guest receives** availability request → Responds → Gets confirmation → Planner notified
2. **Complex availability** → "Friday 7-11p, Saturday afternoon" → Parsed correctly  
3. **Guest state cleanup** → Response sent → State cleaned up → Returns to planner mode
4. **Multiple events** → Guest in 2+ events → "update availability" → Multi-event selection

### System Integration:
1. **Phone number handling** → Various formats normalized correctly
2. **Database integrity** → All foreign keys maintained → No orphaned records
3. **Overlap calculation** → Multiple guests → Complex availability → Correct overlaps
4. **AI fallback** → AI service fails → Regex parsing works → User doesn't notice
5. **Performance** → 10+ guests → Availability collection → Overlap calculation → Responsive

---

## 🚨 Common Pitfalls to Avoid

1. **Don't skip phases** - Each builds on the previous one
2. **Test thoroughly** - Don't assume simple cases work in complex scenarios  
3. **Phone number consistency** - Normalize everywhere, store normalized format
4. **Guest state cleanup** - Always clean up after responses to avoid memory leaks
5. **AI error handling** - Always have regex/simple fallbacks
6. **Database transactions** - Use proper transactions for multi-step operations
7. **Message formatting** - Follow exact emoji and formatting patterns from REBUILD_GUIDE.md

---

## ✅ Implementation Success Metrics

- **Phase 1**: Basic SMS works, database saves correctly
- **Phase 2**: Complete planner workflow without AI
- **Phase 3**: Guest availability system functional  
- **Phase 4**: Overlap detection calculates meeting times
- **Phase 5**: Venue system provides suggestions
- **Phase 6**: AI enhancements work with fallbacks

**Final Success**: A new user can plan an event end-to-end via SMS, guests can respond with availability, and the system finds optimal meeting times and venues.
