# SMS Event Planner v2 - Complete Rebuild Documentation

## 🎯 Overview

SMS Event Planner is an SMS-based event planning application that manages conversational workflows through text messages. Planners coordina🍸 Perfect! Looking for Drinks in west village.e with guests, collect availability, find optimal times, suggest venues, and track RSVPs - all via SMS.

## 🏗️ Core Architecture

### Key Principles
1. **Everyone is a Planner by Default**: All users are planners unless they have an active guest state
2. **Per-Message Guest State Cleanup**: Guest states are cleaned up after each response
3. **Handler Pattern**: Each workflow stage has a focused handler (50-100 lines)
4. **Service Layer**: Business logic separated into services

### Main Components
- **SMSRouter**: Main routing logic in `app/routes/sms.py`
- **Workflow Handlers**: Stage-specific handlers in `app/handlers/`
- **Service Layer**: Business logic in `app/services/`
- **Database Models**: SQLAlchemy models in `app/models/`

## 📱 Complete User Flows & Message Templates

### Planner Flow (Complete Journey)

#### 1. Welcome & Setup
**Trigger**: First time user texts anything
```
🎉 Welcome to Gatherly!

What's your name?
```

**User responds**: `Aaron`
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

#### 2. Guest Collection Phase
**Main Flow - First-time users** (no saved contacts):
**User adds guest**: `Aaron 9145606464`
```
✅ Added: Aaron (9145606464)

Guest list:
- Aaron

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

Contacts:
1. Aaron (9145606464)

Add more guests, or reply 'done' when finished.
```

**Main Flow - Adding second guest**: `Jude 15105935336`
```
✅ Added: Jude (5105935336)

Guest list:
- Aaron
- Jude

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

Contacts:
1. Aaron (9145606464)
2. Jude (5105935336)

Add more guests, or reply 'done' when finished.
```

**For Returning Users** (with saved contacts):
```
Let's plan your event!

Who's coming?

Contacts:
1. Aaron (9145606464)
2. Jude (5105935336)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

Add one guest at a time.

💡 Commands:
- 'Remove contact'
- 'Restart'
```

##### 2a. Side Command: "reset account"
**User types**: `reset account`
```
🔄 Account reset 

What's your name?
```
*Returns to step 1 - Welcome & Setup*

##### 2b. Side Command: "remove contact" 
**User types**: `remove contact`
```
Which contacts would you like to remove?

1. Aaron (9145606464)
2. Jude (5105935336)

Reply with the number of your choice (e.g., 1,2) or say 'restart' to go back.
```

**User selects contact**: `1`
```
Removed:

- Aaron (9145606464)

Who's coming?

Contacts:
1. Jude (5105935336)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

Add one guest at a time.

💡 Commands:
**User restarts**: `restart`
```
Let's plan your event!

Who's coming?

Contacts:
1. Aaron (9145606464)
2. Jude (5105935336)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').
```
*Returns to step 2 - Guest Collection Phase*

##### 2c. Edge Case: Invalid guest format
**User types**: `John Doe` (missing phone)
```
❌ Please include both name and phone number.

Format: Name, Phone Number
Example: John Doe, 123-456-7890

Try again:
```

##### 2d. Edge Case: Invalid phone number
**User types**: `John Doe, 123`
```
❌ Please provide a valid 10-digit phone number.

Example: John Doe, 123-456-7890

Try again:
```

##### 2e. Edge Case: Duplicate guest
**User types**: `John Doe, 5551234567` (already added)
```
❌ John Doe (5551234567) is already on the guest list.

Add a different guest or say 'done' when finished.
```

##### 2f. Edge Case: Contact selection with no contacts
**User types**: `1,2` (but no saved contacts)
```
❌ You don't have any saved contacts yet.

Please add guests with their phone numbers:
Format: Name, Phone Number
Example: John Doe, 123-456-7890
```

##### 2g. Edge Case: Invalid contact selection
**User types**: `1,5` (contact 5 doesn't exist)
```
❌ Invalid contact numbers. You have 2 saved contacts.

Contacts:
1. John Doe (1234567890)
2. Sarah Smith (1234567890)

Select valid numbers (e.g. '1,2') or add new guests.
```

##### 2h. Completion: "done" command
**User types**: `Done`
```
Great! Now let's set some dates.

When would you like to have your event?

Examples:
- 'Next Friday and Saturday'
- 'December 15-17'
- '8/1, 8/3, 8/5'
```
*Proceeds to step 3 - Date Collection Phase*

#### 3. Date Collection Phase
**Main Flow** - System prompt:
```
Great! Now let's set some dates.

When would you like to have your event?

Examples:
- 'Next Friday and Saturday'
- 'December 15-17'
- '8/1, 8/3, 8/5'
```

**User responds**: `Saturday and Sunday`

*Proceeds to step 4 - Confirmation Menu*

##### 3a. Side Command: "restart"
**User types**: `restart`
```
Let's plan your event!

Who's coming?

Contacts:
1. Aaron (9145606464)
2. Jude (5105935336)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').
```
*Returns to step 2 - Guest Collection Phase*

##### 3b. Edge Case: Invalid date format
**User types**: `Tomorrow` (ambiguous)
```
❌ I couldn't understand those dates. Please be more specific.

Examples:
- 'Saturday and Sunday'
- 'December 15-17'
- '8/1, 8/3, 8/5'
- 'Next Friday and Saturday'

Try again:
```

##### 3c. Edge Case: Past dates
**User types**: `August 15, 2024` (past date)
```
❌ Those dates are in the past. Please choose future dates.

Examples:
- 'Next Friday and Saturday'
- 'December 15-17'
- '8/1, 8/3, 8/5'

Try again:
```

##### 3d. Edge Case: Too many dates
**User types**: `Monday, Tuesday, Wednesday, Thursday, Friday, Saturday, Sunday`
```
❌ That's a lot of dates! Please choose 1-4 dates to make coordination easier.

Examples:
- 'Friday and Saturday'
- 'December 15-17'

Try again:
```


#### 4. Confirmation Menu (3 Options)
**Main Flow** - System shows:
```
Got it, planning for:
- Saturday, August 30

Guest list:
- John (5105935336)

Would you like to:
1. Request guest availability
2. Change the dates
3. Add more guests

Reply with 1, 2, or 3.
```

##### 4a. Option 1: Request guest availability
**User types**: `1`
*Proceeds to step 5 - Availability Collection Phase*

##### 4b. Option 2: Change the dates  
**User types**: `2`
```
What dates are you thinking for your event?

You can say things like:
- 'Saturday and Sunday'
- '7/12,7/13,7/14'
- '8/5-8/12'
```
*Returns to step 3 - Date Collection Phase*

##### 4c. Option 3: Add more guests
**User types**: `3`
```
Who else is coming?

Contacts:
1. Aaron (9145606464)
2. Jude (5105935336)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

💡 Commands:
- 'Remove contact'
- 'Restart'
```
*Returns to step 2 - Guest Collection Phase*

##### 4d. Side Command: "restart"
**User types**: `restart`
```
Let's plan your event!

Who's coming?

Contacts:
1. Aaron (9145606464)
2. Jude (5105935336)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').
```
*Returns to step 2 - Guest Collection Phase*

##### 4e. Edge Case: Invalid menu option
**User types**: `4` or `pizza`
```
❌ Please reply with 1, 2, or 3 to choose an option.

Would you like to:
1. Request guest availability
2. Change the dates  
3. Add more guests

Reply with 1, 2, or 3.
```

#### 5. Availability Collection Phase
**Main Flow** - After choosing option 1:
```
💌 Availability requests sent via SMS!

Send 'Add Guests' to add more guests
```

#### 5a. Real-time Guest Response Notifications

**First guest responds**:
```
✅ Aline has provided their availability!

📊 1/5 guests have responded
⏳ Waiting for 4 more guests

Press 1 to view current overlaps
```

**Second guest responds**:
```
✅ Gina has provided their availability!

📊 2/5 guests have responded  
⏳ Waiting for 3 more guests

Press 1 to view current overlaps
```
##### 5b. Command: "add guest" / "add guests"
**User types**: `add guest`
```
Who would you like to add?

Add guests as: Name, Phone
(E.g., John Doe, 123-456-7890)

Add one guest at a time.
```
*Transitions to `adding_guest` stage, then returns to availability collection after adding*

##### 5c. Command: "1" (view overlaps)
**User types**: `1`
```
📊 Availability Status:

✅ Responded: 2/5
⏳ Pending: 3

Still waiting for:
- John
- Sarah
- Mike

Send 'remind' to send follow-up messages or wait for more responses.
```

**When everyone responds**:
```
📊 Availability Status:

✅ Responded: 5/5  
⏳ Pending: 0

🎉 Everyone has responded!

Press 1 to view current overlaps
```
##### 5e. Command: "remind"
**User types**: `remind`
```
📨 Reminder messages sent to pending guests!

Still waiting for:
- John
- Sarah
- Mike

Send '1' to view current overlaps or 'add guest' to invite more people.
```

##### 5d. Command: "remind"
**User types**: `remind`
```
📨 Reminder messages sent to pending guests!

Still waiting for:
- John
- Sarah
- Mike

Send '1' to view current overlaps or 'add guest' to invite more people.
```

##### 5e. Side Command: "restart"
**User types**: `restart`
```
Let's plan your event!

Who's coming?

Contacts:
1. Aaron (9145606464)
2. Jude (5105935336)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').
```
*Returns to step 2 - Guest Collection Phase*

##### 5e. Edge Case: No guests added yet
**User types**: `1` (but no guests have been added)
```
❌ You haven't added any guests yet. Add guests first with 'add guest'.
```

##### 5f. Edge Case: Invalid command during waiting
**User types**: `pizza` (unrecognized command)
```
❌ I'm not sure what you mean. 

Available commands:
- '1' to view availability status
- 'add guest' to invite more people  
- 'remind' to nudge pending guests
- 'restart' to start over
```

#### 5a. Guest Responses (Planner Receives Notifications)
**When guests respond, planner gets real-time notifications**:

**First guest responds**:
```
✅ John has provided their availability:

- Saturday 2pm-6pm

💭 Preferences: "I'm vegetarian and prefer quieter restaurants"

📊 1/1 guests have responded
🎉 Everyone has responded!

Press 1 to view current overlaps
```

**If multiple guests, ongoing status**:
```
✅ Sarah has provided their availability:

- Saturday 6pm-10pm

💭 Preferences: "Let's do something outdoors"

📊 2/3 guests have responded
⏳ Waiting for 1 more guest

Press 1 to view current overlaps
```

**Automatic transition when everyone responds**:
```
✅ Jude has provided their availability!

🎉 Everyone has responded!

Would you like to:
1. Pick a time
2. Add more guests
```

*User presses `1`:*
```
🕒 Best available timeslots:

1. Sun, 8/31: 4pm-11:59pm
Attendance: 75%
Available: Alex, Gina, Jude

2. Mon, 9/1: 12am-6pm
Attendance: 75%
Available: Alex, Gina, Yash

3. Mon, 9/1: 5pm-10pm
Attendance: 75%
Available: Alex, Aline, Gina

4. Sun, 8/31: 1pm-11:59pm
Attendance: 60%
Available: Alex, Jude

5. Mon, 9/1: 12am-10pm
Attendance: 60%
Available: Alex, Gina

Reply with the number of your preferred option (e.g. 1,2,3)
```

#### 6. Time Selection Phase
**Main Flow** - When user presses `1` to view overlaps:
```
🕒 Best available timeslots:

1. Fri, 8/30: 6:00pm-10:00pm
   Attendance: 100% (3 guests)
   Available: John, Sarah, Mike

2. Sat, 8/31: 2:00pm-6:00pm  
   Attendance: 67% (2 guests)
   Available: John, Sarah

Reply with the number of your preferred time (e.g. 1,2,3), send 'remind' to nudge guests, or send 'add guest' to invite more people
```

##### 6a. Selecting a time slot
**User types**: `1`
*Proceeds to step 7 - Activity Collection Phase*

##### 6b. Command: "add guest"
**User types**: `add guest`
```
Who would you like to add?

Add guests as: Name, Phone
(E.g., John Doe, 123-456-7890)
```
*Adds guest, sends availability request, recalculates overlaps*

##### 6c. Command: "remind"
**User types**: `remind`
```
📨 Reminder messages sent to pending guests!

I'll update the overlaps as more people respond.
```

##### 6d. Side Command: "restart"
**User types**: `restart`
```
Let's plan your event!

Who's coming?

Contacts:
1. Aaron (9145606464)
2. Jude (5105935336)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').
```
*Returns to step 2 - Guest Collection Phase*

##### 6e. Edge Case: No overlaps found
```
❌ No overlapping times found.

Guest availability:

📅 Friday, August 29
👤 John
🕐 2pm - 11:59pm

📅 Saturday, August 30
👤 John  
🕐 4pm - 5pm

📅 Sunday, August 31
👤 John
🕐 3pm - 4pm

Say 'restart' to try with new guests or dates
```

##### 6f. Edge Case: Invalid time selection
**User types**: `5` (when only 3 options available)
```
❌ Please choose from the available options (1, 2, or 3).

🕒 Best available timeslots:

1. Fri, 8/30: 6:00pm-10:00pm
2. Sat, 8/31: 2:00pm-6:00pm

Reply with 1 or 2.
```

#### 7. Activity Collection Phase
**Main Flow** - After selecting time:
```
Perfect! Time selected. Now for the activity:

🍕 Enter a venue/activity (e.g., Joe's Pizza, Hangout at Jude's)

🧠 Or text '1' for activity suggestions
```

##### 7a. Direct venue/activity entry
**User types**: `Drinks in west village`
*Proceeds to step 9 - Final Confirmation Phase*

##### 7b. Option "1" for activity suggestions
**User types**: `1`
```
What would you like to do and where?

Examples:
- 'Sushi in Williamsburg'
- 'Coffee in Tribeca'  
- 'Bowling in Queens'
```

**User responds**: `Drinks in west village`
*Proceeds to step 8 - Venue Selection Phase*

##### 7c. Side Command: "restart"
**User types**: `restart`
```
Let's plan your event!

Who's coming?

Contacts:
1. Aaron (9145606464)
2. Jude (5105935336)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').
```
*Returns to step 2 - Guest Collection Phase*

##### 7d. Edge Case: Vague activity
**User types**: `fun`
```
❌ Please be more specific about the activity.

Examples:
- 'Drinks in west village'
- 'Italian dinner in Manhattan'
- 'Coffee and catch up in Brooklyn'

Try again:
```

##### 7e. Edge Case: Location only
**User types**: `Manhattan`
```
❌ Please be more specific about the activity.

Examples:
- 'Drinks in Manhattan'
- 'Dinner in Manhattan'
- 'Coffee in Manhattan'

Try again:
```

##### 7f. Edge Case: Activity only  
**User types**: `Pizza`
```
❌ Please be more specific about the activity.

Examples:
- 'Pizza in Brooklyn'
- 'Pizza in Manhattan'
- 'Pizza near Times Square'

Try again:
```

#### 8. Venue Selection Phase
**AI generates venue suggestions**:
```
� Perfect! Looking for Drinks in west village.

Here are some great options:

1. Employees Only
https://www.google.com/maps/search/?api=1&query=Employees+Only+West+Village
- Speakeasy-style bar known for craft cocktails in West Village.

2. The Garret
https://www.google.com/maps/search/?api=1&query=The+Garret+West+Village
- Hidden cocktail bar above a burger joint in West Village.

3. Little Branch
https://www.google.com/maps/search/?api=1&query=Little+Branch+West+Village
- Intimate jazz bar with expertly crafted cocktails in West Village.

Select an option (1,2,3) or select:
4. Generate a new list
5. Select a new activity
```

##### 8a. Venue selection
**User types**: `1`
*Proceeds to step 9 - Final Confirmation Phase*

##### 8b. Option "4" - Generate new list
**User types**: `4`
```
🔄 Let me find different options for Drinks in west village...

Here are some other great options:

1. [New venue options...]
2. [New venue options...]
3. [New venue options...]

Select an option (1,2,3) or select:
4. Generate a new list  
5. Select a new activity
```

##### 8c. Option "5" - Select new activity
**User types**: `5`
```
🍕 Enter a venue/activity (e.g., Joe's Pizza, Hangout at Jude's)

🧠 Or text '1' for activity suggestions
```
*Returns to step 7 - Activity Collection Phase*

##### 8d. Side Command: "restart"
**User types**: `restart`
```
Let's plan your event!

Who's coming?

Contacts:
1. Aaron (9145606464)
2. Jude (5105935336)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').
```
*Returns to step 2 - Guest Collection Phase*

##### 8e. Edge Case: Invalid venue selection
**User types**: `6` (when only 3 venues + 2 options available)
```
❌ Please choose from the available options (1,2,3,4, or 5).

Select an option (1,2,3) or select:
4. Generate a new list
5. Select a new activity
```

##### 8f. Edge Case: AI venue generation fails
```
😕 I'm having trouble finding venues right now. 

Please try:
1. Being more specific (e.g., 'Italian restaurant in west village')
2. Choosing a different activity 
Or reply 'restart' to start over

What would you like to do?
```

#### 9. Final Confirmation Phase
**Main Flow** - After selecting venue:
```
🎉 Event Ready to Send!

📅 Date: Friday, August 30
🕒 Time: 6:00pm-10:00pm  
🏢 Activity: Olive Garden Times Square
👥 Attendees: John, Sarah, Mike

Would you like to:
1. Send invitations to guests
2. Set a start time
3. Edit details (date/venue/guests)

Or reply 'restart' to start over with a new event
```

##### 9a. Option "1" - Send invitations
**User types**: `1`
*Proceeds to step 10 - RSVP Collection Phase*

##### 9b. Option "2" - Set start time
**User types**: `2`
```
What time should the event start?

Current time range: 6:00pm-10:00pm

Examples:
- '7pm'
- '6:30pm'
- '8:00pm'

Enter start time:
```

**User sets time**: `7pm`
```
✅ Start time set to 7:00pm

🎉 Event Ready to Send!

📅 Date: Friday, August 30
🕒 Time: 7:00pm
🏢 Venue: Olive Garden Times Square
👥 Attendees: John, Sarah, Mike

Ready to send invitations? Reply '1' to send.
```

##### 9c. Option "3" - Edit details
**User types**: `3`
```
What would you like to edit?

1. Change the date
2. Change the venue
3. Add guests
4. Remove guests

Reply with 1, 2, 3, or 4.
```

##### 9d. Edit commands
**User types**: `edit date`
```
📅 Current date: Sunday, 8/31

Enter new date (e.g., 'Monday 9/1', 'Tuesday September 3'):
```
*User provides new date, system updates event and returns to confirmation menu*

**User types**: `edit venue`
*Returns to step 8 - Venue Selection Phase*

**User selects option 3**: Add guests
```
👥 Current guests: Alex, Gina, Jude

Contacts:
1. Aaron (9145606464)
2. John (5105935336)

Select contacts (e.g. '1,2') or add new guests (e.g. 'Sarah Smith, 123-456-7890').
```
*User provides selection or new guests, system adds them and returns to confirmation menu*

**User selects option 4**: Remove guests
```
👥 Current guests:
1. Alex
2. Gina  
3. Jude

Select guests to remove (e.g., '1,3' or '2'):
```
*User selects guests by number, system removes them and returns to confirmation menu*

##### 9e. Side Command: "restart"
**User types**: `restart`
```
Let's plan your event!

Who's coming?

Contacts:
1. Aaron (9145606464)
2. Jude (5105935336)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').
```
*Returns to step 2 - Guest Collection Phase*

##### 9f. Edge Case: Invalid option
**User types**: `4` or `pizza`
```
❌ Please choose from the available options.

Would you like to:
1. Send invitations to guests
2. Set a start time  
3. Edit details (date/venue/guests)

Or reply 'restart' to start over.
```

#### 10. RSVP Collection Phase
**After sending invites**:
```
📨 Event invitations sent!

Your event: Friday, Aug 30 at Lombardi's Pizza
Guests: John, Sarah, Mike

I'll notify you as guests respond!
```

**Planner receives real-time RSVP notifications**:
```
👍 John is going!

📊 1/3 guests have responded
⏳ Waiting for 2 more guests
```
```

**Available commands**:
- `1` → Send final invitations to all guests
- `2` → Set specific start time
- `3` → Edit menu (date, venue, add guests, remove guests)
- `restart` → Start completely over

#### 11. RSVP Tracking Phase
**After sending invitations**:
```
🎉 Invitations sent!

Your guests will receive:
- Event details (date, time, venue)
- Google Maps link
- RSVP instructions

I'll notify you as guests respond!
```

**Planner receives real-time RSVP notifications**:
```
👍 John is going!

📊 1/3 guests have responded
⏳ Waiting for 2 more guests
```

### Guest Flow (7-Step Preferences System)

#### Step 1: Availability Request
**Main Flow** - Guest receives:
```
Hi John! Aaron wants to hang out on one of these days:

- Friday, August 30
- Saturday, August 31

👥 With: Sarah and Mike

Reply with your availability and we'll find common times!🗓️ 

You can say things like:

- 'Friday 2-6pm, Saturday after 4pm'
- 'Friday all day, Saturday evening'
- 'Friday after 3pm'
- 'Busy' (if you're not available any of these days)
```

##### 1a. Edge Case: "Busy" response
**Guest responds**: `Busy`
```
Thanks for letting us know you're not available. Aaron will see your response.

If your schedule changes, feel free to reach out to Aaron directly!
```
*Guest state cleaned up, returns to planner mode*

##### 1b. Edge Case: Unclear availability 
**Guest responds**: `Maybe sometime`
```
I couldn't understand your availability. Please try again with something like:

• 'Friday 2-6pm, Saturday after 4pm'
• 'Friday all day, Saturday evening'  
• 'Friday after 3pm'
• 'Busy' (if you're not available)

Reply with your availability:
```

##### 1c. Edge Case: Questions about event
**Guest responds**: `What kind of event is this?`
```
Aaron is organizing a hangout! Here are the proposed dates:

- Friday, August 30
- Saturday, August 31

👥 With: Sarah and Mike

Please reply with your availability for these dates.
```

#### Step 2: Guest Provides Availability
**Main Flow** - Guest responds: `Saturday after 2pm`

```
Got it! Here's what I recorded:

📅 Your availability:
- Saturday 2pm-11:59pm

1. Confirm availability  
2. Change availability
```

```

##### 2a. Edge Case: Partial parsing with errors
**Guest responds**: `Friday after 2pm and Saturday morning maybe`
```
I understood some of your availability but need clarification:

✅ Got: Friday after 2pm
❌ Unclear: "Saturday morning maybe"

Could you be more specific about Saturday? For example:
- 'Saturday 9am-12pm'
- 'Saturday morning'
- 'Saturday not available'
```

##### 2b. Edge Case: Invalid time format
**Guest responds**: `Friday 25:00pm`
```
I couldn't understand that time format. Please use standard times like:

• 'Friday 2-6pm'
• 'Friday after 2pm'  
• 'Friday morning'
• 'Friday all day'

Try again:
```

#### Step 3: Availability Confirmation
**Guest selects option 1**: `1`
```
Confirmed! Do you have any activity preferences?

Examples:
- "Let's do something outdoors"
- "Drinks"  
- "Italian food"
- "No preferences"

Just reply with your thoughts! 💭
```

##### 3a. Guest selects option 2: Change availability
**Guest selects**: `2`
*Returns to availability input step*

#### Step 4: Activity Preferences Collection
**Guest responds with preference**: `Bowling`
```
Got it! Let me confirm everything:

📅 Your availability:
- Saturday 2pm-11:59pm

Activity preference: Bowling

Is this all correct?

1. Yes, send to planner
2. Change my availability  
3. Change my preferences
```

##### 4a. Option "2" - Change availability
**Guest selects**: `2`
*Returns to Step 2 - availability input*

##### 4b. Option "3" - Change preferences  
**Guest selects**: `3`
*Returns to Step 4 - preferences input*

#### Step 5: Final Submission
**Guest selects option 1**: `1`
```
Perfect! Thanks for sharing your availability and preferences. Aaron will use this to plan something great! 🎯

You can always text 'update availability' if you need to make changes.
```
*Guest state cleaned up, returns to planner mode*
**Guest responds**: `3` or `maybe`
```
Please choose an option:

1️⃣ Yes, that's correct
2️⃣ Let me change my times

Reply with 1 or 2.
```

#### Step 4: Preference Collection
**Main Flow** - Guest responds: `I'm vegetarian and prefer quieter restaurants`

##### 4a. Alternative: No preferences
**Guest responds**: `No preferences` or `I'm up for anything`
*Both are valid and proceed to Step 5*

##### 4b. Alternative: Specific activity request
**Guest responds**: `Let's do drinks somewhere with good cocktails`
*Valid preference, proceeds to Step 5*

##### 4c. Edge Case: Very long preference
**Guest responds**: `[Very long detailed preference over SMS limit]`
```
Thanks for the detailed preferences! I've recorded your thoughts for Aaron.
```
*System truncates but saves the preference*

#### Step 5: Final Review & Confirmation
**Main Flow**:
```
Perfect! Here's your complete response:

📅 Your availability:
- Friday 7:00 PM-11:00 PM
- Saturday 2:00 PM-6:00 PM

💭 Your preferences:
"I'm vegetarian and prefer quieter restaurants"

1. Send to planner
2. Change my availability  
3. Change my preferences
```

##### 5a. Option "2" - Change availability
**Guest responds**: `2`
```
What's your availability for these dates?

- Friday, August 30  
- Saturday, August 31

You can say things like:
• 'Friday 2-6pm, Saturday after 4pm'
• 'Friday all day, Saturday evening'
```
*Returns to Step 2*

##### 5b. Option "3" - Change preferences  
**Guest responds**: `3`
```
Any preferences for the hangout? For example:
- "Let's do something outdoors"
- "I'd prefer somewhere quiet to chat"
- "I'm up for anything!"
- "No preferences"

Just reply with your thoughts! 💭
```
*Returns to Step 4*

##### 5c. Edge Case: Invalid menu choice
**Guest responds**: `4` or `send it`
```
Please choose an option:

1. Send to planner
2. Change my availability
3. Change my preferences

Reply with 1, 2, or 3.
```

#### Step 6: Final Confirmation
**Guest responds**: `1`

```
Perfect! I've sent your availability and preferences to Aaron. They'll let everyone know once they pick the final time! 🎉
```

#### Step 7: Enhanced Planner Notification
**Planner receives**:
```
✅ John has provided their availability:

- Friday 7pm-11pm
- Saturday 2pm-6pm  

💭 Preferences: "I'm vegetarian and prefer quieter restaurants"

📊 2/3 guests have responded
⏳ Waiting for 1 more guest

Press 1 to view current overlaps
```

### RSVP Flow (Final Invitations)

#### Guest Receives Final Invitation
```
🎉 You're invited!

📅 Date: Friday, August 30
🕒 Time: 7:00pm-10:00pm
🏢 Venue: Olive Garden Times Square
https://www.google.com/maps/search/Olive+Garden+Times+Square+Manhattan

Planned by: Aaron

Please reply 'Yes', 'No', or 'Maybe' to confirm your attendance!
```

#### Guest RSVP Responses
**Guest responds**: `Yes`
```
🎉 Great! You're confirmed for the event.
```

**Planner receives notification**:
```
👍 John is going!

📊 2/3 guests have responded  
⏳ Waiting for 1 more guest
```

## 🔧 Global Commands & Edge Cases (Available Anytime)

### Universal Commands for Planners

#### "restart" / "reset" 
**Available**: All workflow stages
**User types**: `restart` or `reset`
```
Let's plan your event!

Who's coming?

Contacts:
1. Aaron (9145606464)
2. Jude (5105935336)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').

Add one guest at a time.

💡 Commands:
- 'Remove contact'
- 'Restart'
```
*Cancels current event, clears event data, returns to guest collection with saved contacts*

#### "add guest" 
**Available**: During availability collection, time selection, final confirmation
**User types**: `add guest`
```
Who would you like to add?

Add guests as: Name, Phone
(E.g., John Doe, 123-456-7890)
```
*Temporarily transitions to guest collection, then returns to previous stage*

#### "remove contact"
**Available**: During guest collection when contacts exist
**User types**: `remove contact`
```
Which contacts would you like to remove?

1. Aaron (9145606464)
2. Jude (5105935336)

Reply with the number of your choice (e.g., 1,2) or say 'restart' to go back.
```

**User selects**: `1`
```
Removed:

- Aaron (9145606464)

Who's coming?

Contacts:
1. Jude (5105935336)

Select contacts (e.g. '1,3') or add new guests (e.g. 'John Doe, 123-456-7890').
```

#### "1" (View overlaps)
**Available**: During availability collection and time selection phases
**User types**: `1`
```
🕒 Best available timeslots:

1. Fri, 8/30: 6:00pm-10:00pm
   Attendance: 100% (2 guests)
   Available: John, Sarah

Reply with the number of your preferred time.
```

#### "remind" 
**Available**: During availability collection phase
**User types**: `remind`
```
📨 Reminder messages sent to pending guests!

Still waiting for:
- Mike

Send '1' to view current overlaps or 'add guest' to invite more people.
```

### Universal Edge Cases

#### Unrecognized Commands
**User types**: `pizza` or random text during any workflow stage
```
❌ I'm not sure what you mean.

Available commands:
- 'restart' to start over
- [stage-specific commands listed]

Or continue with [current workflow step].
```

#### Empty Messages
**User sends**: ` ` (empty or whitespace only)
```
Please send a message. 

[Current workflow prompt repeated]
```

#### Command Context Conflicts
**Example**: User types `1` during guest collection (not a menu stage)
```
❌ I don't understand '1' in this context.

Please add a guest with: Name, Phone Number
Example: John Doe, 123-456-7890

Or say 'done' when finished.
```

#### System Errors
**When database/AI/external service fails**:
```
😕 Something went wrong on our end. Please try again in a moment.

If the problem continues, reply 'restart' to start over.
```

#### Rate Limiting 
**When user sends too many messages quickly**:
```
⏳ Please wait a moment before sending another message.

Your event planning will continue shortly.
```

#### Invalid Phone Numbers During Any Stage
**When planner texts from different number mid-flow**:
```
🆔 I don't recognize this number. 

If you're planning an event, please text from your original number or reply with your name to start fresh.
```

### Guest-Specific Edge Cases

#### Wrong Number/Mistaken Identity
**Guest receives availability request but doesn't know planner**:
```
I think you might have the wrong number. If Aaron didn't invite you to an event, please ignore this message.

If you do know Aaron and want to respond, just reply with your availability!
```

#### Late Responses
**Guest responds after planner has finalized plans**:
```
Thanks for responding! Aaron has already finalized the plans for this event, but I've noted your availability for future events.
```

#### Technical Issues During Guest Flow
**When guest state is corrupted/expired**:
```
Sorry, there was a technical issue. Please contact Aaron directly about the event details.
```

### Command Routing Priority
1. **System maintenance commands** (`restart`, emergency responses)
2. **Menu-specific numbered options** (when in confirmation menus)
3. **Global workflow commands** (`add guest`, `remind`)
4. **Stage-specific handlers** (current workflow step)
5. **Error fallback** (unrecognized input handling)

### Universal Commands for Guests

#### "update availability"
**Available**: Anytime for users who are guests in active events
**User types**: `update availability`

**Single active event**:
```
Event planned by: Aaron
Your current availability: Saturday 2pm-11:59pm
Your preferences: Bowling

Would you like to:
1. Update availability
2. Update preferences  
3. Cancel
```

**Multiple active events**:
```
You're a guest in these events:

1. Event planned by: Aaron
   Your availability: Saturday 2pm-11:59pm
   Preferences: Bowling

2. Event planned by: Sarah  
   Your availability: Friday 6pm-10pm
   Preferences: No preferences

Which event would you like to update? (1 or 2)
```

*User selects event → Transitions to awaiting_availability stage for that specific event*

**No active events**:
```
You're not currently a guest in any active events.
```

## 🏗️ System Architecture

### SMS Router Implementation

```python
class SMSRouter:
    """Routes SMS messages using 'everyone is a planner by default' pattern"""
    
    def route_message(self, phone_number: str, message: str) -> str:
        # 1. Check for temporary guest state (invitation responses only)
        guest_state = GuestState.query.filter_by(phone_number=normalized_phone).first()
        if guest_state:
            response = self._handle_guest_message(guest_state, message)
            # Cleanup guest state if completed
            return response
            
        # 2. Default: Handle as planner (everyone is a planner unless responding to invitations)
        planner = self._get_or_create_planner(normalized_phone)
        return self._handle_planner_message(planner, message)
```

### Handler Architecture

**Base Handler Pattern:**
```python
@dataclass
class HandlerResult:
    success: bool
    message: str
    next_stage: Optional[str] = None
    error_code: Optional[str] = None

class BaseWorkflowHandler(ABC):
    def __init__(self, event_service, guest_service, message_service, ai_service, venue_service=None):
        # Dependency injection of shared services
        
    @abstractmethod
    def handle_message(self, event: Event, message: str) -> HandlerResult:
        pass
```

**Stage-Specific Handlers (app/handlers/):**
```
guest_collection_handler.py          # Stage: collecting_guests
date_collection_handler.py           # Stage: collecting_dates  
confirmation_menu_handler.py         # Stage: awaiting_confirmation
availability_tracking_handler.py     # Stage: collecting_availability
add_guest_handler.py                 # Stage: adding_guest
time_selection_handler.py            # Stage: selecting_time
partial_time_selection_handler.py    # Stage: selecting_partial_time
activity_collection_handler.py       # Stage: collecting_activity
venue_selection_handler.py           # Stage: selecting_venue
final_confirmation_handler.py        # Stage: final_confirmation
start_time_setting_handler.py        # Stage: setting_start_time

# Guest Flow Handlers
guest_availability_handler.py        # Guest availability collection
```

**Global Command Handlers:**
- Reset/restart commands
- Add guest during workflow
- Remind pending guests
- **NEW:** Update availability command

### Service Layer Architecture

**Core Services (app/services/):**
```
event_workflow_service.py      # Event CRUD and workflow state management
guest_management_service.py    # Guest operations and state tracking  
message_formatting_service.py  # SMS message template generation
ai_processing_service.py       # Natural language parsing (dates, venues, preferences)
venue_service.py              # AI venue suggestions and matching
availability_service.py       # Availability overlap calculations
sms_service.py                # Twilio SMS sending
service_manager.py            # Singleton service sharing for performance

# NEW SERVICES NEEDED:
preference_service.py         # ContactPreference learning and suggestions
```

**Service Manager Pattern:**
```python
# Performance optimization: Shared services to avoid 75ms→5ms per message
def get_shared_services():
    return (event_service, guest_service, message_service, 
            ai_service, venue_service, availability_service)
```

### Missing Components for Rebuild

**1. Remove Deprecated Handler:**
- `location_collection_handler.py` (no collecting_location stage)

**2. Add PreferenceService:**
```python
class PreferenceService:
    def save_preference(self, contact_id: int, event_id: int, preference_text: str)
    def get_contact_preferences(self, contact_id: int, limit=10) -> List[ContactPreference]
    def generate_activity_suggestions(self, guest_contact_ids: List[int]) -> Dict
    def cleanup_old_preferences(self, contact_id: int, max_preferences=10)
```

**3. Add Global Command Handler:**
- Update availability command routing
- Multi-event selection interface
- Guest state reactivation for updates

**4. Enhanced AI Integration:**
- Preference parsing from natural language
- Smart activity suggestions based on group preferences
- Venue weighting by collective guest preferences

## 🗄️ Database Schema

### Core Models

```python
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

class GuestState:
    id: Integer
    phone_number: String (normalized)
    event_id: Integer → Event
    current_state: String
    state_data: JSON (stores conversation context)
    expires_at: DateTime (24 hours from creation)

class Availability:
    id: Integer
    event_id: Integer → Event
    guest_id: Integer → Guest
    date: Date
    start_time: Time
    end_time: Time
    all_day: Boolean

class Contact:
    id: Integer
    planner_id: Integer → Planner
    name: String
    phone_number: String
    created_at: DateTime

class ContactPreference:
    id: Integer
    contact_id: Integer → Contact
    event_id: Integer → Event
    preference_text: Text
    created_at: DateTime
```

## � Required Service Implementations

### PreferenceService (NEW)

```python
class PreferenceService:
    """Manages contact preference learning and suggestions"""
    
    def save_preference(self, contact_id: int, event_id: int, preference_text: str) -> ContactPreference:
        """Save raw preference text from guest response"""
        # Create new ContactPreference record
        # Cleanup old preferences if >10 for this contact
        
    def get_contact_preferences(self, contact_id: int, limit: int = 10) -> List[ContactPreference]:
        """Get recent preferences for a contact, most recent first"""
        return ContactPreference.query.filter_by(contact_id=contact_id)\
            .order_by(ContactPreference.created_at.desc())\
            .limit(limit).all()
            
    def generate_group_suggestions(self, contact_ids: List[int]) -> Dict:
        """Generate activity suggestions based on group's collective preferences"""
        # Analyze preferences from all contacts
        # Weight by frequency and recency
        # Return categorized suggestions
        
    def get_personalized_prompt(self, contact_id: int) -> str:
        """Generate personalized preference prompt for repeat guests"""
        preferences = self.get_contact_preferences(contact_id, limit=3)
        if preferences:
            recent_prefs = [p.preference_text for p in preferences[:2]]
            return f"💭 You previously enjoyed: {', '.join(recent_prefs)}\nOr share new preferences!"
        return "💭 Any activity preferences?"
        
    def cleanup_old_preferences(self, contact_id: int, max_preferences: int = 10):
        """Remove oldest preferences beyond the limit"""
        old_preferences = ContactPreference.query.filter_by(contact_id=contact_id)\
            .order_by(ContactPreference.created_at.desc())\
            .offset(max_preferences).all()
        for pref in old_preferences:
            pref.delete()
```

### Enhanced AI Service Updates

```python
class AIProcessingService:
    # Existing methods...
    
    def extract_preferences_from_text(self, text: str) -> List[str]:
        """Extract individual preferences from natural language"""
        # Parse "I'm down for italian or mexican" → ["italian", "mexican"]
        # Handle complex preference expressions
        
    def suggest_activities_for_group(self, group_preferences: List[str], location_hint: str = None) -> List[str]:
        """Generate activity suggestions based on group's collective preferences"""
        # Weight overlapping preferences higher
        # Consider location context if provided
        # Return ranked activity suggestions
```

### Global Command Extensions

```python
# Add to SMSRouter._handle_planner_message()
def handle_global_commands(self, message: str, planner: Planner) -> Optional[str]:
    message_lower = message.lower().strip()
    
    if message_lower == 'update availability':
        return self._handle_update_availability_command(planner.phone_number)
    
def _handle_update_availability_command(self, phone_number: str) -> str:
    """Handle the new update availability global command"""
    # Find all active events where this phone number is a guest
    active_events = self._find_active_events_for_guest(phone_number)
    
    if len(active_events) == 0:
        return "You're not currently a guest in any active events."
    elif len(active_events) == 1:
        # Single event - show details and options
        return self._format_single_event_update_menu(active_events[0])
    else:
        # Multiple events - show selection menu
        return self._format_multiple_event_selection_menu(active_events)
```

## �🔄 Workflow Stages

1. **`waiting_for_name`** → New planner signup
2. **`collecting_name`** → Getting planner's name
3. **`collecting_guests`** → Adding guest names/phones
4. **`collecting_dates`** → Natural language date parsing
5. **`awaiting_confirmation`** → 3-option confirmation menu
6. **`collecting_availability`** → Sending/tracking guest responses
7. **`adding_guest`** → Special state for adding guests mid-flow
8. **`selecting_time`** → Choosing optimal time slots
9. **`collecting_activity`** → Activity type for venue matching
10. **`selecting_venue`** → AI venue suggestions with voting
11. **`final_confirmation`** → Complete event summary

### Guest States
- **`awaiting_availability`** → Initial availability input
- **`awaiting_preferences`** → Preference collection  
- **`awaiting_final_confirmation`** → Review all details
- **`awaiting_rsvp`** → RSVP yes/no/maybe response
- **`completed`** → Ready for cleanup

## 🧩 Key Implementation Details

### SMS Router (`app/routes/sms.py`)

The central routing logic implements "everyone is a planner by default":

```python
def route_message(phone_number: str, message: str) -> str:
    # 1. Normalize phone number to 10 digits
    normalized_phone = normalize_phone_number(phone_number)
    
    # 2. Check for active guest state (expires after 24 hours)
    guest_state = GuestState.query.filter_by(
        phone_number=normalized_phone
    ).filter(GuestState.expires_at > datetime.utcnow()).first()
    
    # 3. If guest state exists:
    if guest_state:
        # Route to guest availability handler
        response = _handle_guest_message(guest_state, message)
        # Clean up guest state after response if completed
        if guest_state.current_state == 'completed':
            db.session.delete(guest_state)
            db.session.commit()
    else:
        # Get/create planner and route to workflow
        planner = _get_or_create_planner(normalized_phone)
        response = _handle_planner_message(planner, message)
    
    return response
```

### Phone Number Normalization

**Critical for guest state matching:**
```python
def normalize_phone_number(phone: str) -> str:
    # Remove all non-digits
    digits = re.sub(r'\D', '', phone)
    
    # Remove leading 1 if 11 digits (US country code)
    if len(digits) == 11 and digits.startswith('1'):
        digits = digits[1:]
    
    # Validate length
    if len(digits) != 10:
        raise ValueError(f"Invalid phone number: {phone}")
    
    return digits
```

### Availability Parsing System

Two-tier parsing approach:

1. **AI parsing** with OpenAI (handles complex natural language)
2. **Regex fallback** (handles common patterns like "2-4pm", "afternoon")

**Supported formats**:
- "Friday after 6pm" 
- "Saturday 2-6pm"
- "Sunday all day"
- "Friday 7-11p, Saturday 11-5"
- Time-only for single-day events: "2-4pm", "afternoon", "evening"
- "Busy" → Guest not available

### Overlap Calculation Algorithm

```python
def calculate_availability_overlaps(event_id: int) -> List[Dict]:
    # 1. Get all availability records for guests who responded
    # 2. Group by date and time slots
    # 3. Find overlapping windows (≥2 hours, ≥1 guest)
    # 4. Count available guests per slot
    # 5. Return sorted by most guests, then by date
    # 6. Limit to top 5 options
```

### Add Guest Mid-Flow Logic

Special handling for adding guests after availability collection:

```python
# When planner says "add guest" during availability tracking:
# 1. Set previous_workflow_stage = current_stage
# 2. Transition to 'adding_guest' stage  
# 3. After adding guest, send availability request
# 4. Return to previous_workflow_stage
# 5. Recalculate overlaps if in selecting_time stage
```

## 🔧 Environment Setup

### Required Environment Variables
```env
# Database
DATABASE_URL=postgresql://user:pass@host:port/dbname

# Twilio SMS
TWILIO_ACCOUNT_SID=your_account_sid
TWILIO_AUTH_TOKEN=your_auth_token  
TWILIO_PHONE_NUMBER=+1234567890

# OpenAI for AI parsing
OPENAI_API_KEY=your_api_key

# Flask Configuration  
FLASK_APP=wsgi.py
FLASK_ENV=production
SECRET_KEY=your_secret_key
```

### Key Dependencies
```txt
Flask==2.3.3
SQLAlchemy==2.0.21
Flask-SQLAlchemy==3.0.5
Flask-Migrate==4.0.5
twilio==8.9.1
openai==0.28.0
psycopg2-binary==2.9.9
gunicorn==21.2.0
phonenumbers==8.13.22
```

## ✅ Rebuild Checklist

### Core Components to Implement

**📂 Database Models:**
- [ ] ContactPreference model with event_id, contact_id, preference_text
- [ ] Update Contact model relationships
- [ ] Database migration for new table

**🔄 Handlers (app/handlers/):**
- [ ] Remove: `location_collection_handler.py` (deprecated)
- [ ] Update: Activity collection handler (remove location references)
- [ ] All existing handlers (guest_collection, date_collection, etc.)
- [ ] Global command handler for "update availability"

**⚙️ Services (app/services/):**
- [ ] **NEW:** `preference_service.py` - ContactPreference CRUD and suggestions
- [ ] Update: `ai_processing_service.py` - Add preference parsing methods
- [ ] Update: `sms_router.py` - Add update availability command routing
- [ ] All existing services (event_workflow, guest_management, etc.)

**🎯 Key Features:**
- [ ] Guest preference learning (save raw text with event context)
- [ ] Smart activity suggestions based on group preferences  
- [ ] "Update availability" global command with multi-event selection
- [ ] Enhanced guest flow with preference collection
- [ ] Personalized preference prompts for repeat guests

**🔧 Architecture Updates:**
- [ ] Remove all "location collection" references from codebase
- [ ] Update workflow stages list (remove collecting_location)
- [ ] Add PreferenceService to service_manager.py shared services
- [ ] Update handler dependency injection for new service

**📱 User Experience:**
- [ ] Activity collection phase (no separate location phase)
- [ ] Guest preference collection with examples
- [ ] Smart edit commands (inline date/guest updates)
- [ ] Automatic transition when all guests respond
- [ ] Enhanced activity suggestions with preference context

**🌐 Web Components:**
- [ ] Landing page with app description and phone signup
- [ ] Admin dashboard for database management and metrics
- [ ] User onboarding flow (signup → welcome SMS)

### Testing Priorities

**🧪 Critical Flows:**
- [ ] Full planner workflow (new signup → final confirmation)
- [ ] Guest availability collection with preferences
- [ ] Update availability command (single & multiple events)
- [ ] Preference learning and suggestion generation
- [ ] Edit commands (date, venue, guests)
- [ ] Global commands (restart, add guest, remind)

**📊 Data Validation:**
- [ ] ContactPreference records created correctly
- [ ] Max 10 preferences per contact maintained
- [ ] Guest state cleanup working properly
- [ ] Event workflow stage transitions accurate

## � Critical Implementation Details

### 🕐 Date & Time Parsing System

The app has sophisticated parsing for both **planner date selection** (Saturday/Sunday) and **guest availability** (7p, 4-5, after 2pm) with AI + regex fallback.

#### **Planner Date Parsing** (`DateCollectionHandler`)
```python
def _ai_parse_dates(self, text: str) -> dict:
    """AI parsing for date collection with strict JSON format"""
    prompt = f"""Parse dates from: "{text}"
    Today is {datetime.now().strftime('%A, %B %d, %Y')}
    
    CRITICAL INSTRUCTIONS:
    1. Return ONLY valid JSON - no extra text
    2. ALWAYS look forward in time - never return past dates
    3. Single day = NEXT occurrence only
    4. "Monday and Tuesday" = BOTH dates (next occurrences)
    5. Date ranges include ALL dates between start and end
    
    Examples:
    "Friday" → {{"success": true, "dates": ["2025-08-15"], "dates_text": "Friday, August 15"}}
    "Monday and Tuesday" → {{"success": true, "dates": ["2025-08-11", "2025-08-12"], "dates_text": "Monday and Tuesday, August 11-12"}}
    """
    
def _simple_parse_dates(self, text: str) -> dict:
    """Regex fallback for common patterns"""
    text_lower = text.lower()
    today = datetime.now()
    
    # Handle "Friday and Saturday" combinations
    if 'friday' in text_lower and 'saturday' in text_lower:
        next_friday = today + timedelta(days=((4 - today.weekday()) % 7))
        if next_friday.date() == today.date():
            next_friday = today + timedelta(days=7)
        next_saturday = next_friday + timedelta(days=1)
        return {
            'success': True,
            'dates': [next_friday.strftime('%Y-%m-%d'), next_saturday.strftime('%Y-%m-%d')],
            'dates_text': f"Friday and Saturday, {next_friday.strftime('%B %-d')}-{next_saturday.strftime('%-d')}"
        }
    
    # Single day patterns for each weekday...
```

#### **Guest Availability Parsing** (`GuestAvailabilityHandler`)
```python
def _ai_parse_availability(self, message: str, context: dict) -> dict:
    """Complex availability parsing with event context"""
    # Build context with actual event dates
    event_dates_context = ""
    if context and context.get('event_dates'):
        date_mappings = []
        for date_str in context['event_dates']:
            date_obj = datetime.strptime(date_str, '%Y-%m-%d')
            day_name = date_obj.strftime('%A')
            formatted_date = date_obj.strftime('%B %-d')
            date_mappings.append(f"{day_name} = {date_str} ({formatted_date})")
        event_dates_context = f"Available dates: {', '.join(date_mappings)}"
    
    prompt = f"""Parse availability from: "{message}"
    {event_dates_context}
    
    CRITICAL: Match day names to exact event dates above.
    
    Time parsing rules:
    - "7p" = 7:00pm (19:00)
    - "7-11p" = 7:00pm-11:00pm (19:00-23:00) 
    - "11-5" = 11:00am-5:00pm (11:00-17:00)
    - "Friday after 2pm" = Friday 2:00pm-11:59pm (14:00-23:59)
    - "afternoon" = 12:00pm-6:00pm (12:00-18:00)
    
    Examples:
    "Friday 7-11p" → {{"success": true, "available_dates": [{{"date": "[FRIDAY_DATE]", "start_time": "19:00", "end_time": "23:00", "all_day": false}}]}}
    """

def _parse_shorthand_time(self, spec: str) -> dict:
    """Parse shorthand like '7-11p', '11-5', '7p'"""
    # Pattern 1: Mixed am/pm - "9a-12p"
    mixed_pattern = r'(\d{1,2})\s*([ap])\s*-\s*(\d{1,2})\s*([ap])'
    
    # Pattern 2: Single suffix - "7-11p", "11-5"  
    range_pattern = r'(\d{1,2})\s*-\s*(\d{1,2})\s*([ap]m?)?'
    
    # Smart defaults for no suffix:
    # "7-11" = 7pm-11pm, "11-5" = 11am-5pm
    
def _parse_time_only_spec(self, spec: str, target_date: datetime) -> list:
    """Handle single-day events with time-only input"""
    # "2-4", "afternoon", "before 6pm"
    # Convert relative times to specific date+time
```

### ⚖️ Overlap Detection Algorithm

Complex business logic for finding optimal meeting times with multiple constraints.

#### **Core Overlap Calculation** (`AvailabilityService`)
```python
def calculate_availability_overlaps(self, event_id: int, show_individual_availability: bool = False) -> List[Dict]:
    """Calculate optimal meeting times from guest availability"""
    # Get availability records with valid guests who responded
    availabilities = Availability.query.join(Guest).filter(
        Availability.event_id == event_id,
        Guest.availability_provided == True
    ).all()
    
    # Group by date
    date_overlaps = {}
    for availability in availabilities:
        date_key = availability.date.isoformat()
        if date_key not in date_overlaps:
            date_overlaps[date_key] = {
                'date': availability.date,
                'guests': []
            }
        
        guest_info = {
            'guest_id': availability.guest_id,
            'guest_name': availability.guest.name,
            'start_time': availability.start_time,
            'end_time': availability.end_time,
            'all_day': availability.all_day
        }
        date_overlaps[date_key]['guests'].append(guest_info)
    
    # Calculate overlaps for each date
    for date_data in date_overlaps.values():
        if len(date_data['guests']) >= 1:
            date_overlaps_list = self._calculate_time_overlap(
                date_data['guests'], 
                show_individual_availability
            )

def _calculate_time_overlap(self, guest_availabilities: List[Dict], show_individual_availability: bool = False) -> List[Dict]:
    """Find time windows where multiple guests overlap"""
    # Case 1: All guests are all-day
    all_day_guests = [g for g in guest_availabilities if g['all_day']]
    timed_guests = [g for g in guest_availabilities if not g['all_day']]
    
    if len(all_day_guests) >= 2 and len(timed_guests) == 0:
        return [{
            'start_time': '08:00',
            'end_time': '23:59', 
            'all_day': True,
            'available_guests': sorted([g['guest_name'] for g in all_day_guests]),
            'guest_count': len(all_day_guests)
        }]
    
    # Case 2: Mixed or all timed guests
    # Get all time boundary points
    time_points = set()
    for guest in timed_guests:
        time_points.add(guest['start_time'])
        time_points.add(guest['end_time'])
    
    # Find overlapping windows (2+ guests, 2+ hours minimum)
    overlaps = []
    time_points = sorted(time_points)
    
    for i in range(len(time_points)):
        for j in range(i + 1, len(time_points)):
            interval_start = time_points[i]
            interval_end = time_points[j]
            
            # Count guests available during entire interval
            available_guests = []
            for guest in guest_availabilities:
                if guest['all_day'] or (
                    guest['start_time'] <= interval_start and 
                    guest['end_time'] >= interval_end
                ):
                    available_guests.append(guest['guest_name'])
            
            # Require 2+ guests and 2+ hour duration
            if len(available_guests) >= 2:
                duration_hours = calculate_duration(interval_start, interval_end)
                if duration_hours >= 2.0:
                    overlaps.append({
                        'start_time': interval_start.strftime('%H:%M'),
                        'end_time': interval_end.strftime('%H:%M'),
                        'available_guests': sorted(available_guests),
                        'guest_count': len(available_guests),
                        'duration_hours': duration_hours
                    })
    
    # Remove redundant overlaps - keep longest duration per guest set
    # Sort by guest count (desc) then start time
    return overlaps[:5]  # Top 5 options
```

### 🏢 AI Venue Suggestion System

Multi-layered venue suggestions with exclusion logic and Google Maps integration.

#### **Venue Service Implementation** (`VenueService`)
```python
def get_venue_suggestions(self, activity: str, location: str, exclude_previous: bool = False, previous_venues: List[Dict] = None) -> List[Dict]:
    """Generate venue suggestions with AI primary, curated fallback"""
    # Convert food terms: "chinese food" → "Chinese restaurants"
    processed_activity = self._convert_food_terms(activity)
    
    # Try AI suggestions first
    ai_result = self._get_ai_venue_suggestions(
        processed_activity, location, 
        exclude_previous=exclude_previous,
        previous_venues=previous_venues
    )
    
    if ai_result.get('success') and ai_result.get('venues'):
        return ai_result['venues']
    
    # Fallback to curated suggestions
    return self._get_curated_venue_suggestions(processed_activity, location)

def _get_ai_venue_suggestions(self, activity: str, location: str, exclude_previous: bool = False, previous_venues: List[Dict] = None) -> Dict:
    """AI-powered venue suggestions with exclusion"""
    # Build exclusion text if needed
    exclude_text = ""
    if exclude_previous and previous_venues:
        venue_names = [venue.get('name', '') for venue in previous_venues]
        if venue_names:
            exclude_text = f"""
🚫 CRITICAL EXCLUSION REQUIREMENT: You MUST NOT suggest any of these previously suggested venues: {', '.join(venue_names)}
🚫 These venues are FORBIDDEN and must be completely avoided."""
    
    prompt = f"""You are a local venue expert. Suggest 3 real, specific venues for "{activity}" in {location}.{exclude_text}

🔄 CRITICAL UNIQUENESS REQUIREMENT: Every venue must be completely NEW and DIFFERENT.

CRITICAL LINK FORMAT RULES:
- ALWAYS use Google Maps search format: https://www.google.com/maps/search/?api=1&query=VenueName+ActualLocation
- Do NOT use direct website URLs - always Google Maps format
- Replace spaces with + in venue names and locations

For each venue provide:
1. Real venue name (not generic) with actual location if different from {location}
2. Brief description (MAX 15 words) highlighting specialization in "{activity}"
3. Consistent Google Maps link format

Examples:
"Xi'an Famous Foods" → "https://www.google.com/maps/search/?api=1&query=Xi'an+Famous+Foods+Williamsburg"

Return JSON:
{{
    "success": true,
    "venues": [
        {{
            "name": "Specific Real Venue Name",
            "description": "Concise description in 15 words or less", 
            "link": "https://www.google.com/maps/search/?api=1&query=VenueName+Location"
        }}
    ]
}}"""

def _get_curated_venue_suggestions(self, activity: str, location: str) -> List[Dict]:
    """Fallback curated suggestions with Google Maps links"""
    curated_venues = {
        'coffee': [
            {'name': 'Blue Bottle Coffee', 'description': 'Hip artisanal coffee shop', 'link': None},
            {'name': 'Stumptown Coffee', 'description': 'Portland-based specialty coffee', 'link': None}
        ],
        'chinese': [
            {'name': "Xi'an Famous Foods", 'description': 'Hand-pulled noodles and spicy dishes', 'link': 'https://www.xianfoods.com/'},
            {'name': 'Nom Wah Tea Parlor', 'description': 'Traditional dim sum', 'link': 'https://nomwah.com/'}
        ]
        # ... more categories
    }
    
    # Determine venue type from activity
    activity_lower = activity.lower()
    venue_type = 'coffee'  # default
    
    for key in curated_venues.keys():
        if key in activity_lower:
            venue_type = key
            break
    
    venues = curated_venues.get(venue_type, curated_venues['coffee'])
    
    # Add Google Maps links for venues without direct links
    for venue in venues:
        if not venue.get('link'):
            search_query = f"{venue['name']} {location}"
            encoded_query = urllib.parse.quote_plus(search_query)
            venue['link'] = f"https://www.google.com/maps/search/?api=1&query={encoded_query}"
    
    return venues

# Venue exclusion logic in handler
elif message_lower == 'new list':
    # Accumulate ALL previous venues for exclusion (not just recent)
    all_previous = event.venue_suggestions or []
    venues = self.venue_service.get_venue_suggestions(
        activity=event.activity,
        location=event.location, 
        exclude_previous=True,
        previous_venues=all_previous  # Pass complete history
    )
    
    if venues:
        # Extend list (don't replace) to maintain exclusion history
        if event.venue_suggestions:
            event.venue_suggestions.extend(venues)
        else:
            event.venue_suggestions = venues
```

#### **Key Implementation Rules:**

1. **Date Parsing:** AI primary with regex fallback, forward-looking dates only, context-aware for guest responses
2. **Overlap Detection:** 2+ guests minimum, 2+ hours duration, handles all-day vs timed availability mixing  
3. **Venue Suggestions:** AI with consistent Google Maps links, cumulative exclusion tracking, curated fallbacks

These systems handle the complex edge cases that caused issues in earlier iterations through layered parsing approaches and robust business logic.

## �🚀 Deployment Configuration

### Dockerfile
```dockerfile
FROM python:3.12-slim

WORKDIR /app

# Install PostgreSQL dependencies
RUN apt-get update && apt-get install -y \
    gcc libpq-dev postgresql-client \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["gunicorn", "wsgi:app", "--bind", "0.0.0.0:$PORT", "--workers", "1"]
```

### WSGI Entry Point (`wsgi.py`)
```python
import os
from app import create_app

app = create_app('production')

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 8000))
    app.run(host='0.0.0.0', port=port)
```

## 🔍 Advanced Features

### Contact Memory System
- Automatically saves guests as contacts for future events
- Shows contact list during guest collection
- Allows selection by number (e.g., "1,3" to select contacts 1 and 3)
- "Remove contact" command for contact management

### Smart Time Display
- Converts 24-hour to 12-hour format for user-friendly display
- Handles "all day" availability specially
- Shows duration and guest count for overlap options

### Error Handling & Validation
- Input validation for phone numbers and names
- Graceful fallback when AI parsing fails
- User-friendly error messages
- Automatic retry mechanisms

### Performance Optimizations
- Efficient overlap calculation for large guest lists
- Cached venue suggestions
- Indexed database queries on phone numbers
- Batch operations for availability requests

## 🐛 Common Issues & Solutions

1. **Phone Number Mismatches**: Always normalize before database operations
2. **Guest State Persistence**: Clean up after responses to avoid stuck states  
3. **Duplicate Availability**: Service layer prevents duplicate entries
4. **AI Parsing Failures**: Regex fallback ensures availability is always captured
5. **Time Zone Issues**: Currently assumes local time zone (future enhancement needed)

## 🎯 Critical Success Factors

1. **Exact Message Formatting**: Follow emoji and structure patterns precisely
2. **State Management**: Proper guest state cleanup is essential
3. **Phone Number Handling**: Consistent normalization across all components
4. **Error Recovery**: Graceful handling of parsing failures and edge cases
5. **Performance**: Efficient overlap calculation for events with many guests

This documentation captures the complete functionality as implemented, including all routes, commands, message templates, and architectural decisions needed for a successful rebuild.

## 🌐 Web Components

### Landing Page (`/`)

**Purpose**: User onboarding and app explanation

**Features**:
```html
<!DOCTYPE html>
<html>
<head>
    <title>Gatherly - SMS Event Planning</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        /* Modern, clean design with mobile-first responsive layout */
        body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; }
        .hero { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); }
        .signup-form { max-width: 400px; margin: 0 auto; padding: 2rem; }
        .phone-input { width: 100%; padding: 1rem; font-size: 1.1rem; border-radius: 8px; }
        .submit-btn { background: #4CAF50; color: white; padding: 1rem 2rem; border: none; border-radius: 8px; }
    </style>
</head>
<body>
    <!-- Hero Section -->
    <section class="hero">
        <h1>🎉 Plan Events via Text Message</h1>
        <p>Gatherly makes event planning effortless. Just text us and we'll help you coordinate with friends, find times that work, and discover great venues.</p>
    </section>

    <!-- How It Works -->
    <section class="how-it-works">
        <h2>How Gatherly Works</h2>
        <div class="steps">
            <div class="step">
                <h3>1. 📱 Text to Start</h3>
                <p>Enter your phone number below or text us directly to begin planning your event.</p>
            </div>
            <div class="step">
                <h3>2. 👥 Add Your Friends</h3>
                <p>Tell us who you want to invite. We'll ask them about their availability via text.</p>
            </div>
            <div class="step">
                <h3>3. 📅 Pick Perfect Times</h3>
                <p>We'll find when everyone's available and suggest the best times for your event.</p>
            </div>
            <div class="step">
                <h3>4. 🏢 Discover Great Venues</h3>
                <p>Get personalized venue suggestions based on your activity and everyone's preferences.</p>
            </div>
            <div class="step">
                <h3>5. 🎉 Send Invitations</h3>
                <p>Once everything's set, we'll send final invitations with all the details and venue links.</p>
            </div>
        </div>
    </section>

    <!-- Signup Form -->
    <section class="signup">
        <div class="signup-form">
            <h2>Get Started</h2>
            <p>Enter your phone number to receive your first text and start planning!</p>
            
            <form id="signup-form" method="POST" action="/signup">
                <input type="tel" 
                       id="phone" 
                       name="phone" 
                       placeholder="(555) 123-4567" 
                       class="phone-input"
                       required>
                <button type="submit" class="submit-btn">Start Planning! 🚀</button>
            </form>
            
            <p class="disclaimer">
                <small>By signing up, you'll receive text messages from Gatherly. Standard messaging rates may apply. 
                Text STOP to opt out anytime.</small>
            </p>
        </div>
    </section>

    <!-- Features Section -->
    <section class="features">
        <h2>Why Choose Gatherly?</h2>
        <ul>
            <li>✨ <strong>No App Downloads</strong> - Works entirely via text messages</li>
            <li>🤖 <strong>Smart Coordination</strong> - Automatically finds when everyone's free</li>
            <li>🎯 <strong>Personalized Suggestions</strong> - Learns your group's preferences over time</li>
            <li>📍 <strong>Venue Discovery</strong> - Get suggestions with direct Google Maps links</li>
            <li>⚡ <strong>Lightning Fast</strong> - Plan events in minutes, not hours</li>
            <li>🔒 <strong>Privacy First</strong> - Your data stays secure and private</li>
        </ul>
    </section>

    <!-- FAQ -->
    <section class="faq">
        <h2>Frequently Asked Questions</h2>
        <details>
            <summary>How much does Gatherly cost?</summary>
            <p>Gatherly is free to use! You only pay standard text messaging rates from your carrier.</p>
        </details>
        <details>
            <summary>What types of events can I plan?</summary>
            <p>Any social gathering! Dinners, drinks, coffee meetups, parties, outdoor activities, and more.</p>
        </details>
        <details>
            <summary>How many people can I invite?</summary>
            <p>You can invite as many friends as you'd like. Gatherly works great for both small and large groups.</p>
        </details>
        <details>
            <summary>What if my friends don't respond?</summary>
            <p>You can send reminders and view current overlaps even with partial responses to keep planning moving.</p>
        </details>
    </section>

    <script>
        // Phone number formatting and validation
        document.getElementById('phone').addEventListener('input', function(e) {
            let value = e.target.value.replace(/\D/g, '');
            if (value.length >= 6) {
                value = value.replace(/(\d{3})(\d{3})(\d{4})/, '($1) $2-$3');
            } else if (value.length >= 3) {
                value = value.replace(/(\d{3})(\d{1,3})/, '($1) $2');
            }
            e.target.value = value;
        });

        // Form submission
        document.getElementById('signup-form').addEventListener('submit', function(e) {
            e.preventDefault();
            
            const phone = document.getElementById('phone').value;
            const submitBtn = document.querySelector('.submit-btn');
            
            // Disable button during submission
            submitBtn.disabled = true;
            submitBtn.textContent = 'Sending...';
            
            fetch('/signup', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({ phone: phone })
            })
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    document.querySelector('.signup-form').innerHTML = `
                        <div class="success">
                            <h3>🎉 Welcome to Gatherly!</h3>
                            <p>Check your phone - you should receive a welcome text message shortly!</p>
                            <p>Reply with your name to start planning your first event.</p>
                        </div>`;
                } else {
                    alert(data.message || 'Something went wrong. Please try again.');
                    submitBtn.disabled = false;
                    submitBtn.textContent = 'Start Planning! 🚀';
                }
            })
            .catch(error => {
                console.error('Error:', error);
                alert('Something went wrong. Please try again.');
                submitBtn.disabled = false;
                submitBtn.textContent = 'Start Planning! 🚀';
            });
        });
    </script>
</body>
</html>
```

### Signup Route (`/signup`)

**Backend Implementation**:
```python
from flask import Flask, render_template, request, jsonify
from app.services.sms_service import SMSService

@app.route('/signup', methods=['POST'])
def signup():
    try:
        data = request.get_json()
        phone_number = data.get('phone', '').strip()
        
        if not phone_number:
            return jsonify({'success': False, 'message': 'Phone number is required'})
        
        # Normalize phone number
        normalized_phone = normalize_phone_number(phone_number)
        
        # Check if user already exists
        existing_planner = Planner.query.filter_by(phone_number=normalized_phone).first()
        if existing_planner:
            return jsonify({
                'success': False, 
                'message': f'This number is already registered. Text us directly to continue planning!'
            })
        
        # Send welcome SMS
        sms_service = SMSService()
        welcome_message = "🎉 Welcome to Gatherly!\n\nWhat's your name?"
        
        success = sms_service.send_sms(normalized_phone, welcome_message)
        
        if success:
            # Create planner record in waiting_for_name state
            new_planner = Planner(
                phone_number=normalized_phone,
                workflow_stage='collecting_name'
            )
            new_planner.save()
            
            return jsonify({
                'success': True, 
                'message': 'Welcome message sent! Check your phone.'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Failed to send welcome message. Please check your phone number.'
            })
            
    except ValueError as e:
        return jsonify({'success': False, 'message': str(e)})
    except Exception as e:
        logger.error(f"Signup error: {e}")
        return jsonify({'success': False, 'message': 'Something went wrong. Please try again.'})
```

### Admin Dashboard (`/admin`)

**Purpose**: Database management and metrics monitoring

**Features**:
```python
from flask import render_template, request, redirect, url_for, flash
from flask_admin import Admin, BaseView, expose
from flask_admin.contrib.sqla import ModelView
from flask_admin.base import MenuLink

# Custom Admin Views
class PlannerAdmin(ModelView):
    column_list = ['id', 'phone_number', 'name', 'workflow_stage', 'created_at']
    column_searchable_list = ['phone_number', 'name']
    column_filters = ['workflow_stage', 'created_at']
    column_sortable_list = ['id', 'phone_number', 'name', 'created_at']
    
    def __init__(self, session):
        super(PlannerAdmin, self).__init__(Planner, session)

class EventAdmin(ModelView):
    column_list = ['id', 'planner.name', 'title', 'workflow_stage', 'status', 'created_at']
    column_searchable_list = ['title', 'planner.name']
    column_filters = ['workflow_stage', 'status', 'created_at']
    column_sortable_list = ['id', 'title', 'created_at']
    
    def __init__(self, session):
        super(EventAdmin, self).__init__(Event, session)

class GuestAdmin(ModelView):
    column_list = ['id', 'name', 'phone_number', 'event.title', 'availability_provided', 'rsvp_status']
    column_searchable_list = ['name', 'phone_number']
    column_filters = ['availability_provided', 'rsvp_status', 'created_at']
    
    def __init__(self, session):
        super(GuestAdmin, self).__init__(Guest, session)

# Metrics Dashboard
class MetricsDashboard(BaseView):
    @expose('/')
    def index(self):
        # Calculate key metrics
        total_planners = Planner.query.count()
        total_events = Event.query.count()
        active_events = Event.query.filter_by(status='planning').count()
        completed_events = Event.query.filter_by(status='completed').count()
        
        # Recent activity (last 7 days)
        from datetime import datetime, timedelta
        week_ago = datetime.utcnow() - timedelta(days=7)
        
        new_planners_week = Planner.query.filter(Planner.created_at >= week_ago).count()
        new_events_week = Event.query.filter(Event.created_at >= week_ago).count()
        
        # Event stage distribution
        stage_counts = db.session.query(
            Event.workflow_stage, 
            db.func.count(Event.id)
        ).group_by(Event.workflow_stage).all()
        
        # Guest response rates
        total_guests = Guest.query.count()
        responded_guests = Guest.query.filter_by(availability_provided=True).count()
        response_rate = (responded_guests / total_guests * 100) if total_guests > 0 else 0
        
        # Popular activities
        popular_activities = db.session.query(
            Event.workflow_data['activity'].astext,
            db.func.count(Event.id)
        ).filter(Event.workflow_data['activity'].isnot(None))\
         .group_by(Event.workflow_data['activity'])\
         .order_by(db.func.count(Event.id).desc())\
         .limit(10).all()
        
        return self.render('admin/metrics.html',
                         total_planners=total_planners,
                         total_events=total_events,
                         active_events=active_events,
                         completed_events=completed_events,
                         new_planners_week=new_planners_week,
                         new_events_week=new_events_week,
                         stage_counts=stage_counts,
                         response_rate=round(response_rate, 1),
                         popular_activities=popular_activities)

# Database Management
class DatabaseManagement(BaseView):
    @expose('/')
    def index(self):
        return self.render('admin/database.html')
    
    @expose('/reset', methods=['POST'])
    def reset_database(self):
        if request.form.get('confirm') == 'RESET':
            try:
                # Clear all tables in reverse dependency order
                ContactPreference.query.delete()
                Availability.query.delete()
                GuestState.query.delete()
                Guest.query.delete()
                Contact.query.delete()
                Event.query.delete()
                Planner.query.delete()
                
                db.session.commit()
                flash('Database reset successfully!', 'success')
            except Exception as e:
                db.session.rollback()
                flash(f'Error resetting database: {str(e)}', 'error')
        else:
            flash('Database reset cancelled - confirmation not provided', 'warning')
        
        return redirect(url_for('databasemanagement.index'))
    
    @expose('/cleanup', methods=['POST'])
    def cleanup_old_data(self):
        try:
            from datetime import datetime, timedelta
            
            # Clean up expired guest states
            expired_states = GuestState.query.filter(
                GuestState.expires_at < datetime.utcnow()
            ).delete()
            
            # Clean up old completed events (>30 days)
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            old_events = Event.query.filter(
                Event.status == 'completed',
                Event.created_at < thirty_days_ago
            ).count()
            
            # Delete associated records first
            for event in Event.query.filter(Event.status == 'completed', Event.created_at < thirty_days_ago):
                ContactPreference.query.filter_by(event_id=event.id).delete()
                Availability.query.filter_by(event_id=event.id).delete()
                Guest.query.filter_by(event_id=event.id).delete()
            
            Event.query.filter(
                Event.status == 'completed',
                Event.created_at < thirty_days_ago
            ).delete()
            
            db.session.commit()
            flash(f'Cleanup completed! Removed {expired_states} expired guest states and {old_events} old events.', 'success')
            
        except Exception as e:
            db.session.rollback()
            flash(f'Error during cleanup: {str(e)}', 'error')
        
        return redirect(url_for('databasemanagement.index'))

# Setup Admin
def create_admin(app):
    admin = Admin(app, name='Gatherly Admin', template_mode='bootstrap3')
    
    # Add model views
    admin.add_view(PlannerAdmin(db.session))
    admin.add_view(EventAdmin(db.session))  
    admin.add_view(GuestAdmin(db.session))
    admin.add_view(ModelView(Contact, db.session))
    admin.add_view(ModelView(GuestState, db.session))
    admin.add_view(ModelView(Availability, db.session))
    admin.add_view(ModelView(ContactPreference, db.session))
    
    # Add custom views
    admin.add_view(MetricsDashboard(name='Metrics', endpoint='metrics'))
    admin.add_view(DatabaseManagement(name='Database', endpoint='database'))
    
    # Add external links
    admin.add_link(MenuLink(name='Back to Landing Page', url='/'))
    
    return admin
```

**Admin Templates**:

`templates/admin/metrics.html`:
```html
{% extends 'admin/base.html' %}

{% block body %}
<h1>📊 Gatherly Metrics Dashboard</h1>

<div class="row">
    <div class="col-md-3">
        <div class="panel panel-primary">
            <div class="panel-heading"><h3>👥 Total Users</h3></div>
            <div class="panel-body"><h2>{{ total_planners }}</h2></div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="panel panel-info">
            <div class="panel-heading"><h3>🎉 Total Events</h3></div>
            <div class="panel-body"><h2>{{ total_events }}</h2></div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="panel panel-success">
            <div class="panel-heading"><h3>⚡ Active Events</h3></div>
            <div class="panel-body"><h2>{{ active_events }}</h2></div>
        </div>
    </div>
    <div class="col-md-3">
        <div class="panel panel-warning">
            <div class="panel-heading"><h3>✅ Completed</h3></div>
            <div class="panel-body"><h2>{{ completed_events }}</h2></div>
        </div>
    </div>
</div>

<div class="row">
    <div class="col-md-6">
        <h3>📈 Recent Activity (7 days)</h3>
        <ul class="list-group">
            <li class="list-group-item">New Users: <span class="badge">{{ new_planners_week }}</span></li>
            <li class="list-group-item">New Events: <span class="badge">{{ new_events_week }}</span></li>
            <li class="list-group-item">Response Rate: <span class="badge">{{ response_rate }}%</span></li>
        </ul>
    </div>
    
    <div class="col-md-6">
        <h3>🎯 Popular Activities</h3>
        <ul class="list-group">
            {% for activity, count in popular_activities %}
            <li class="list-group-item">{{ activity or 'Not specified' }}: <span class="badge">{{ count }}</span></li>
            {% endfor %}
        </ul>
    </div>
</div>

<div class="row">
    <div class="col-md-12">
        <h3>📋 Event Stages Distribution</h3>
        <table class="table table-striped">
            <thead>
                <tr><th>Stage</th><th>Count</th></tr>
            </thead>
            <tbody>
                {% for stage, count in stage_counts %}
                <tr><td>{{ stage }}</td><td>{{ count }}</td></tr>
                {% endfor %}
            </tbody>
        </table>
    </div>
</div>
{% endblock %}
```

`templates/admin/database.html`:
```html
{% extends 'admin/base.html' %}

{% block body %}
<h1>🗄️ Database Management</h1>

<div class="alert alert-info">
    <strong>⚠️ Warning:</strong> These operations affect live data. Use carefully!
</div>

<div class="row">
    <div class="col-md-6">
        <div class="panel panel-danger">
            <div class="panel-heading"><h3>🚨 Reset Database</h3></div>
            <div class="panel-body">
                <p>This will delete ALL data permanently. This action cannot be undone.</p>
                <form method="POST" action="{{ url_for('databasemanagement.reset_database') }}" onsubmit="return confirm('Are you absolutely sure? Type RESET to confirm.')">
                    <div class="form-group">
                        <label>Type "RESET" to confirm:</label>
                        <input type="text" name="confirm" class="form-control" required>
                    </div>
                    <button type="submit" class="btn btn-danger">Reset Database</button>
                </form>
            </div>
        </div>
    </div>
    
    <div class="col-md-6">
        <div class="panel panel-warning">
            <div class="panel-heading"><h3>🧹 Clean Up Old Data</h3></div>
            <div class="panel-body">
                <p>Remove expired guest states and events completed over 30 days ago.</p>
                <form method="POST" action="{{ url_for('databasemanagement.cleanup_old_data') }}">
                    <button type="submit" class="btn btn-warning" onclick="return confirm('Clean up old data?')">
                        Clean Up Old Data
                    </button>
                </form>
            </div>
        </div>
    </div>
</div>

<div class="row">
    <div class="col-md-12">
        <h3>💡 Quick Actions</h3>
        <ul class="list-group">
            <li class="list-group-item">
                <strong>View Records:</strong> Use the navigation menu to browse Planners, Events, Guests, etc.
            </li>
            <li class="list-group-item">
                <strong>Search:</strong> Use the search box in each table to find specific records
            </li>
            <li class="list-group-item">
                <strong>Filter:</strong> Click column headers to filter by specific values
            </li>
            <li class="list-group-item">
                <strong>Delete Individual Records:</strong> Select records and use the delete action
            </li>
        </ul>
    </div>
</div>
{% endblock %}
```

### Security & Access Control

```python
# Admin authentication (basic implementation)
from functools import wraps
from flask import session, request, redirect, url_for

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login', next=request.url))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Simple auth - in production, use proper authentication
        if username == 'admin' and password == os.getenv('ADMIN_PASSWORD'):
            session['admin_logged_in'] = True
            return redirect(url_for('admin.index'))
        else:
            flash('Invalid credentials', 'error')
    
    return render_template('admin/login.html')

# Protect admin routes
@app.before_request
def require_admin_auth():
    if request.endpoint and request.endpoint.startswith('admin.'):
        if not session.get('admin_logged_in'):
            return redirect(url_for('admin_login'))
```

### Environment Variables to Add

```env
# Admin Dashboard
ADMIN_PASSWORD=your_secure_admin_password

# Landing Page 
SITE_NAME=Gatherly
SITE_DESCRIPTION=Plan events effortlessly via text message
```

## 🗄️ Database Hosting Strategy

### Local Development (SQLite)

**For local testing and development, use SQLite** - it's simple and requires no setup:

```python
# config.py - Development configuration
SQLALCHEMY_DATABASE_URI = 'sqlite:///planner.db'
```

**Benefits**:
- ✅ Zero setup required
- ✅ File-based database (`planner.db`)
- ✅ Perfect for testing and development
- ✅ No external dependencies
- ✅ Easy to reset/backup

**Local Development Setup**:
```bash
# Initialize database
python init_db.py

# Run development server
export FLASK_ENV=development
python run.py
```

### Production Hosting (PostgreSQL on Railway)

**For production deployment, use Railway's managed PostgreSQL**:

```python
# config.py - Production configuration with Railway
database_url = os.environ.get('DATABASE_URL')
if database_url and database_url.startswith('postgres://'):
    database_url = database_url.replace('postgres://', 'postgresql://', 1)

SQLALCHEMY_DATABASE_URI = database_url or 'sqlite:///planner.db'
```

**Railway PostgreSQL Benefits**:
- ✅ **Fully managed** - automatic backups, updates, scaling
- ✅ **Built-in monitoring** - performance metrics and alerts
- ✅ **High availability** - 99.9% uptime SLA
- ✅ **Automatic provisioning** - DATABASE_URL env var provided
- ✅ **Easy migrations** - Alembic support
- ✅ **Cost-effective** - Pay only for what you use

### Database Migration Strategy

```python
# migrations/env.py - Alembic configuration
from alembic import context
from sqlalchemy import engine_from_config, pool
from app import create_app, db

def run_migrations_online():
    """Run migrations in 'online' mode."""
    
    # Get current app config
    app = create_app()
    
    with app.app_context():
        connectable = db.engine
        
        with connectable.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=db.metadata,
                compare_type=True,
                compare_server_default=True
            )
            
            with context.begin_transaction():
                context.run_migrations()
```

**Migration Commands**:
```bash
# Create migration
flask db migrate -m "Initial migration"

# Apply migrations
flask db upgrade

# Railway deployment (automatic)
# Railway runs migrations automatically on deploy
```

### Alternative Database Options

#### 1. **Supabase PostgreSQL** (Recommended Alternative)
```env
DATABASE_URL=postgresql://user:pass@db.supabase.co/database
```
- Free tier: 500MB storage, 2 simultaneous connections
- Built-in dashboard and API
- Real-time subscriptions
- Row Level Security

#### 2. **PlanetScale MySQL** (Serverless)
```env
DATABASE_URL=mysql://user:pass@gateway.planetscale.dev/database?sslaccept=strict
```
- Branching database schema like Git
- Serverless scaling
- No connection limits
- Schema deployment protection

#### 3. **Neon PostgreSQL** (Serverless)
```env
DATABASE_URL=postgresql://user:pass@ep-name.region.aws.neon.tech/database
```
- Serverless PostgreSQL
- Autoscaling and auto-pause
- Time-travel queries
- Branch databases

#### 4. **Self-hosted PostgreSQL** (Docker)
```yaml
# docker-compose.yml
version: '3.8'
services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: planner
      POSTGRES_USER: planner
      POSTGRES_PASSWORD: secure_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

volumes:
  postgres_data:
```

### Production Database Configuration

```python
# app/models/__init__.py
from sqlalchemy import event
from sqlalchemy.engine import Engine
import sqlite3

# SQLite optimizations for development
@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    if 'sqlite' in str(dbapi_connection):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA cache_size=1000")
        cursor.execute("PRAGMA temp_store=MEMORY")
        cursor.close()

# PostgreSQL connection pool settings for production
class ProductionConfig(Config):
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 10,
        'pool_recycle': 3600,
        'pool_pre_ping': True,
        'max_overflow': 20
    }
```

### Database Backup Strategy

```python
# scripts/backup_database.py
import os
import subprocess
from datetime import datetime

def backup_railway_database():
    """Backup Railway PostgreSQL database"""
    
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        print("DATABASE_URL not found")
        return
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    backup_file = f"backup_gatherly_{timestamp}.sql"
    
    # Create backup using pg_dump
    cmd = f"pg_dump {database_url} > {backup_file}"
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"✅ Database backup created: {backup_file}")
        
        # Upload to cloud storage (optional)
        # upload_to_s3(backup_file)
        
    else:
        print(f"❌ Backup failed: {result.stderr}")

def restore_from_backup(backup_file):
    """Restore database from backup file"""
    
    database_url = os.getenv('DATABASE_URL')
    cmd = f"psql {database_url} < {backup_file}"
    
    result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    
    if result.returncode == 0:
        print(f"✅ Database restored from: {backup_file}")
    else:
        print(f"❌ Restore failed: {result.stderr}")

# Run backups
if __name__ == "__main__":
    backup_railway_database()
```

### Development vs Production Summary

| Feature | Development (SQLite) | Production (Railway PostgreSQL) |
|---------|---------------------|----------------------------------|
| **Setup** | Zero config | Auto-provisioned |
| **Performance** | Good for < 1000 users | Scales to millions |
| **Backups** | Manual file copy | Automatic daily backups |
| **Concurrent Users** | Limited | Unlimited |
| **Data Size** | < 1GB recommended | Unlimited scaling |
| **Cost** | Free | $5-20/month typical |
| **Migrations** | Manual | Automatic on deploy |

**Recommendation**: 
- 🧪 **Development**: SQLite for simplicity
- 🚀 **Production**: Railway PostgreSQL for reliability and scaling
