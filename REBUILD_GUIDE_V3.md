# SMS Event Planner v3 - Complete Rebuild Documentation

## 🎯 Overview

SMS Event Planner is an SMS-based event planning application that manages conversational workflows through text messages. Planners coordinate with guests, collect availability, find optimal times, suggest venues, and track RSVPs - all via SMS.

## 🏗️ Core Architecture

### Key Principles
1. **Everyone is a Planner by Default**: All users are planners unless they have an active guest state
2. **Per-Message Guest State Cleanup**: Guest states are cleaned up after each response
3. **Handler Pattern**: Each workflow stage has a focused handler (50-100 lines)
4. **Service Layer**: Business logic separated into services
5. **Shorthand Formatting**: All dates/times use shorthand format (e.g., "Fri, 9/6: 3pm")
6. **Working Google Maps Links**: Real venue suggestions with functional search links

### Main Components
- **SMSRouter**: Main routing logic in `app/routes/sms.py`
- **Workflow Handlers**: Stage-specific handlers in `app/handlers/`
- **Service Layer**: Business logic in `app/services/`
- **Database Models**: SQLAlchemy models in `app/models/`

## 📱 Complete User Flows & Message Templates

### Planner Flow (Complete Journey)

#### 1. Welcome & Setup
**Trigger**: First time user texts anything
**Stage**: `collecting_name`
**Handler**: `NameCollectionHandler`

```
🎉 Welcome to Gatherly!

What's your name?
```

**User responds**: `Aaron`
**Response**:
```
Great to meet you, Aaron! 👋
Let's plan your event!

Who's coming?

Add guests as: Name, Phone
(E.g., John Doe, 123-456-7890)

Add one guest at a time.

💡 Commands:
- 'Remove contact'
- 'Restart'
```

**Note**: If user has existing contacts, they see:
```
Great to meet you, Aaron! 👋
Let's plan your event!

Who's coming?

Contacts:
1. John Doe (555-123-4567)
2. Sarah Smith (555-987-6543)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

Add one guest at a time.

💡 Commands:
- 'Remove contact'
- 'Restart'
```

#### 2. Guest Collection Phase
**Stage**: `collecting_guests`
**Handler**: `GuestCollectionHandler`

**Adding guests**:
- User: `John Doe, 555-123-4567`
- Response: `✅ Added: John Doe (555-123-4567)`
- Shows updated guest list and continues prompting

**When user types `done`**:
**Response**:
```
Great! Now let's set some dates.

When would you like to have your event?

Examples:
- 'Next Friday and Saturday'
- 'December 15-17'
- '8/1, 8/3, 8/5'
```

#### 3. Date Collection Phase
**Stage**: `collecting_dates`
**Handler**: `DateCollectionHandler`

**User provides dates**: `Saturday and Sunday`
**Response**:
```
Got it, planning for:
- Saturday, September 7
- Sunday, September 8

Guest list:
- John Doe (555-123-4567)
- Sarah Smith (555-987-6543)

Would you like to:
1. Request guest availability
2. Change the dates
3. Add more guests

Reply with 1, 2, or 3.
```

#### 4. Confirmation Menu Phase
**Stage**: `awaiting_confirmation`
**Handler**: `ConfirmationMenuHandler`

**User selects option 1** (Request guest availability):
**Response**:
```
💌 Availability requests sent to 2 guests!

🔔 You'll get notified as they respond

Commands:
- 'Add Guests' to add more guests
- 'Remind' to send follow-ups
```

**Guest receives**:
```
🎉 Aaron wants to hang out!

📅 Sat, 9/7: 3pm-8pm
📍 The venue

What works for you? Reply with your available times.

Examples:
- 'Friday 3pm-6pm'
- 'Saturday all day'
- 'Sunday morning'

💭 Any activity preferences?
```

#### 5. Availability Collection Phase
**Stage**: `collecting_availability`
**Handler**: `AvailabilityTrackingHandler`

**Planner sees status**:
```
📤 Availability requests sent to 2 guests!

📊 Status: 1/2 guests responded

Commands:
- '1' to view current overlaps
- 'remind' to send reminders
- 'add guest' to invite more people
- 'back' to change dates
- 'restart' to start over
```

**When all guests respond or planner types `1`**:
**Stage**: `selecting_time`
**Handler**: `TimeSelectionHandler`

**If overlaps found**:
```
🎯 Found 2 overlapping times!

📅 Available times (ranked by best fit):

1. Sat, 9/7: 3pm-6pm
   ⏰ 3pm-6pm
   👥 2/2 guests (100%)
   🏆 Score: 9.2
   ✅ Available: John, Sarah

2. Sun, 9/8: 2pm-5pm
   ⏰ 2pm-5pm
   👥 1/2 guests (50%)
   🏆 Score: 6.8
   ✅ Available: John

Reply with the number of your preferred time (e.g., '1', '2', '3').

Commands:
- 'back' to return to availability tracking
- 'refresh' to update overlaps
```

**If no overlaps found**:
```
😔 No overlapping times found. Not a problem! You have options:

Set a time:
- 'Friday at 7pm'
- 'September 7th at 6pm' 
- 'Tomorrow at 8pm'

Or use these commands:
- 'remind' to send reminders
- 'restart' to start over

💡 Tip: If more guests respond, you'll automatically see updated overlaps!
```

#### 6. Time Selection Phase
**Stage**: `selecting_time` or `manual_time_selection`
**Handler**: `TimeSelectionHandler` or `DateCollectionHandler`

**User selects time** (e.g., `1`):
**Response**:
```
✅ Perfect! Time selected: Sat, 9/7: 3pm

🍕 Enter a venue/activity (e.g., Joe's Pizza, Hangout at Jude's)

🧠 Or text '1' for activity suggestions
```

**User manually enters time** (e.g., `Friday at 3pm`):
**Response**:
```
✅ Perfect! Time selected: Fri, 9/6: 3pm

🍕 Enter a venue/activity (e.g., Joe's Pizza, Hangout at Jude's)

🧠 Or text '1' for activity suggestions
```

#### 7. Activity Collection Phase
**Stage**: `collecting_activity`
**Handler**: `ActivityCollectionHandler`

**Option A: Direct venue entry**
**User**: `Joe's Pizza`
**Response**: Goes directly to final confirmation

**Option B: Activity suggestions**
**User**: `1`
**Response**:
```
What would you like to do and where?

Examples:
- 'Sushi in Williamsburg'
- 'Coffee in Tribeca'
- 'Bowling in Queens'
```

**User**: `Sushi in dumbo`
**Response**:
```
🍣 Perfect! Looking for Sushi in dumbo.

Here are some great options:

1. Sugarfish
https://www.google.com/maps/search/Sugarfish+dumbo
- Modern sushi spot with set menus

2. Sushi Seki
https://www.google.com/maps/search/Sushi+Seki+dumbo
- Renowned for omakase and fresh fish

3. Kogane
https://www.google.com/maps/search/Kogane+dumbo
- Casual sushi and ramen eatery

Select an option (1,2,3) or select:
4. Generate a new list
5. Select a new activity
```

#### 8. Venue Selection Phase
**Stage**: `selecting_venue`
**Handler**: `VenueSelectionHandler`

**User selects venue** (e.g., `1`):
**Response**: Goes to final confirmation

#### 9. Final Confirmation Phase
**Stage**: `final_confirmation`
**Handler**: `FinalConfirmationHandler`

**Response**:
```
🎉 Your event is ready!

📅 Sat, 9/7: 3pm
📍 Sugarfish
👥 John, Sarah (2 guests)

What would you like to do?

1. Send invitations
2. Edit details
3. Pick different venue

Reply with 1, 2, or 3.
```

**Edit details menu** (option 2):
```
What would you like to edit?

1. Change the date
2. Change the venue
3. Add guests
4. Remove guests

Reply with 1, 2, 3, or 4.
```

**Edit date** (option 1):
```
Enter a new date and time:

Examples:
- 'Saturday at 3pm'
- 'September 8th at 6pm'
- 'Tomorrow at 8pm'
```

**Edit venue** (option 2):
```
🍕 Enter a venue/activity (e.g., Joe's Pizza, Hangout at Jude's)

🧠 Or text '1' for activity suggestions
```

**Add guests** (option 3):
```
Add more guests:

Contacts:
1. Alex Johnson (555-111-2222)
2. Emma Davis (555-333-4444)

Select contacts (e.g. '1,2') or add new guests (e.g. 'New Person, 555-555-5555').

Reply 'done' when finished.
```

**Remove guests** (option 4):
```
Remove guests:

1. John Doe (555-123-4567)
2. Sarah Smith (555-987-6543)

Reply with the number of the guest to remove (e.g., '1', '2').
```

#### 10. Invitation Sending
**User selects "Send invitations"** (option 1):
**Response**:
```
💌 Event invitations sent! I'll notify you as guests respond!
```

**Event invitations sent to guests**:
```
🎉 You're invited!

📅 Sat, 9/7: 3pm
📍 Sugarfish
👥 John, Sarah

Can you make it? Reply 'Yes', 'No', or 'Maybe'.
```

#### 11. RSVP Tracking Phase
**Stage**: `awaiting_rsvp`
**Handler**: `RSVPHandler`

**Guest responses**:
- `Yes` → `Confirmed! Thanks for responding! 🎉`
- `No` → `Thanks for letting us know! Maybe next time! 😊`
- `Maybe` → `Thanks for responding! We'll keep you updated! 👍`

**Planner sees responses**:
```
📊 RSVP Status:
✅ John Doe - Yes
❌ Sarah Smith - No  

1/2 guests responded
```

#### 12. Event Completion
**Stage**: `idle`
**Handler**: Direct routing in `sms.py`

**Any message from planner**:
```
Let's plan your event!

Who's coming?

Contacts:
1. John Doe (555-123-4567)
2. Sarah Smith (555-987-6543)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

Add one guest at a time.

💡 Commands:
- 'Remove contact'
- 'Restart'
```

### Guest Flow

#### 1. Availability Response
**Stage**: `awaiting_availability`
**Handler**: `GuestAvailabilityHandler`

**Initial message**:
```
🎉 Aaron wants to hang out!

📅 Sat, 9/7: 3pm-8pm
📍 The venue

What works for you? Reply with your available times.

Examples:
- 'Friday 3pm-6pm'
- 'Saturday all day'
- 'Sunday morning'

💭 Any activity preferences?
```

**Guest responds with availability**:
```
Perfect! I've saved your availability.

Do you have any activity preferences?

Examples:
- "Let's do something outdoors"
- "I love Italian food"
- "Somewhere with good cocktails"

Or just reply 'none' if you don't have preferences.
```

**After preferences**:
```
Perfect! I've sent your availability and preferences to the event organizer. They'll let everyone know once they pick the final time! 🎉

Reply 'edit' to change your availability and preferences, or 'plan' to plan your own event.
```

#### 2. Edit/Plan Options
**Reply 'edit'**:
```
Let's update your availability and preferences!

What works for you? Reply with your available times.

Examples:
- 'Friday 3pm-6pm'
- 'Saturday all day'
- 'Sunday morning'
```

**Reply 'plan'**:
```
Great! Let's plan your own event!

What's your name?
```

#### 3. RSVP Response
**After final invitations sent**:
```
🎉 You're invited!

📅 Sat, 9/7: 3pm
📍 Sugarfish
👥 John, Sarah

Can you make it? Reply 'Yes', 'No', or 'Maybe'.
```

## 🔧 Global Commands

### Available Commands by Stage

**Always available**:
- `restart` - Start completely over

**During availability collection**:
- `remind` - Send reminders to guests who haven't responded
- `add guest` - Add more guests to the event
- `1` - View current overlaps

**During time selection**:
- `back` - Return to availability tracking
- `refresh` - Update overlaps

**During final confirmation**:
- `edit` - Access edit menu (1-4 options)

## 🗄️ Database Schema

### Core Models

```python
class Planner(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    phone_number = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    workflow_stage = db.Column(db.String(50), default='collecting_name')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    planner_id = db.Column(db.Integer, db.ForeignKey('planner.id'), nullable=False)
    workflow_stage = db.Column(db.String(50), default='collecting_guests')
    workflow_data = db.Column(JSON, default=dict)
    status = db.Column(db.String(20), default='planning')
    invitations_sent = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Guest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    phone_number = db.Column(db.String(20), nullable=False)
    availability_provided = db.Column(db.Boolean, default=False)
    rsvp_status = db.Column(db.String(20), default='pending')
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class GuestState(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    phone_number = db.Column(db.String(20), nullable=False)
    workflow_stage = db.Column(db.String(50), default='awaiting_availability')
    state_data = db.Column(JSON, default=dict)
    expires_at = db.Column(db.DateTime, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Contact(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    planner_id = db.Column(db.Integer, db.ForeignKey('planner.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    phone_number = db.Column(db.String(20), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Availability(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    guest_id = db.Column(db.Integer, db.ForeignKey('guest.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=True)
    end_time = db.Column(db.Time, nullable=True)
    all_day = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class ContactPreference(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    contact_id = db.Column(db.Integer, db.ForeignKey('contact.id'), nullable=False)
    event_id = db.Column(db.Integer, db.ForeignKey('event.id'), nullable=False)
    preference_text = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
```

## 🎯 Workflow Stages

### Planner Stages
1. `collecting_name` - Getting planner's name
2. `collecting_guests` - Adding guests to event
3. `collecting_dates` - Setting event dates
4. `awaiting_confirmation` - 3-option confirmation menu
5. `collecting_availability` - Waiting for guest responses
6. `selecting_time` - Choosing from overlaps
7. `manual_time_selection` - Manual time entry (no overlaps)
8. `collecting_activity` - Setting venue/activity
9. `selecting_venue` - Choosing from venue suggestions
10. `final_confirmation` - Final event review
11. `awaiting_rsvp` - Tracking RSVPs
12. `idle` - Event completed

### Guest Stages
1. `awaiting_availability` - Waiting for availability response
2. `awaiting_preferences` - Waiting for preference response
3. `awaiting_edit_plan_choice` - Waiting for edit/plan decision
4. `awaiting_rsvp` - Waiting for RSVP response

## 🔧 Key Services

### AIService
- Date/time parsing with shorthand output
- Guest information parsing
- Venue suggestions with working Google Maps links
- Preference extraction

### VenueService
- AI-powered venue suggestions
- Working Google Maps search links
- Curated fallback venues
- Venue formatting for SMS

### OverlapService
- Availability overlap detection
- Time slot ranking and scoring
- Guest coverage calculations

### GlobalCommandService
- Restart command with proper cleanup
- Add guest functionality
- Remind command
- Global command routing

## 📝 Message Formatting Standards

### Date/Time Formatting
- **Shorthand dates**: `Fri, 9/6` instead of `Friday, September 6`
- **Shorthand times**: `3pm` instead of `3:00pm`
- **Combined**: `Fri, 9/6: 3pm` instead of `Friday, September 6 at 3:00pm`
- **No trailing zeros**: `3pm` not `3:00pm`

### Emoji Usage
- 🎉 Event invitations and confirmations
- 📅 Dates and times
- 📍 Venues and locations
- 👥 Guest lists and people
- 🍕 Activity/venue entry
- 🧠 Activity suggestions
- ✅ Confirmations and success
- ❌ Errors and rejections
- 💡 Tips and hints
- 🔗 Links (when appropriate)

### Message Structure
- Clear headers with emojis
- Bulleted lists with dashes
- Consistent spacing
- SMS-optimized length
- Clear action prompts

## 🚀 Implementation Notes

### Key Features Implemented
1. **Shorthand formatting** throughout all messages
2. **Working Google Maps links** for venue suggestions
3. **Complete edit menu functionality** with 4 options (date, venue, add guests, remove guests)
4. **Manual date entry** with proper formatting
5. **Guest state management** with cleanup
6. **RSVP tracking** with status updates
7. **Global commands** with proper routing
8. **AI-powered parsing** for dates, guests, and venues
9. **Preference learning** and storage
10. **Contact management** with add/remove functionality

### Database Cleanup
- Guest states expire automatically
- Restart command cleans up all related data
- Proper foreign key relationships
- JSON columns for flexible workflow data

### Error Handling
- Graceful fallbacks for AI failures
- Defensive programming for missing data
- Clear error messages for users
- Proper logging throughout

This documentation reflects the current state of the SMS Event Planner v3 with all implemented features and improvements.
