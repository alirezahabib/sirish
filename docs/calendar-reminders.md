# Calendar and Reminders commands

Sirish's Calendar and Reminders commands call the native EventKit binary and exit when the requested operation finishes. Build with `./build.sh` or `./setup.sh`. macOS requires separate Calendar and Reminders permissions.

```sh
./sirish calendar status
./sirish calendar calendars
./sirish calendar set-calendar-color CALENDAR_ID '#34C759'
./sirish calendar events START END [CALENDAR_ID]
./sirish calendar create CALENDAR_ID TITLE START END [LOCATION] [NOTES]
./sirish calendar update EVENT_ID ORIGINAL_START START END [TITLE]
./sirish reminders status
./sirish reminders lists
./sirish reminders list LIST_ID
./sirish reminders create LIST_ID TITLE DUE [NOTES] [TIME_ZONE]
./sirish reminders rename LIST_ID REMINDER_ID TITLE [NOTES]
```

Use explicit timezone offsets. Calendar queries have an exclusive end and a maximum range of 366 days. Select actual writable calendar/list IDs. Query fresh IDs before a change and verify the result afterward. Calendar creation can create duplicates; query before retrying an uncertain save. Reminders suppress an exact repeat matching list, title, due time and notes.

Calendar updates target one timed occurrence without attendees. Calendar deletion, invitations, all-day edits and entire recurring-series edits are unsupported. Reminders list reads include completed items. Their section and subtask metadata is not exposed by EventKit; this project does not use UI automation as a fallback. A timed reminder gets an alert at the due time. Title/notes editing preserves its due time and alert; omit NOTES to preserve it, or pass an empty string to clear it.

## Calendar colors

`list_calendars` includes `color` as an sRGB `#RRGGBB` string (or null if unavailable) and `colorEditable`. The MCP tool `set_calendar_color(calendar_id, color)` accepts exactly six hex digits prefixed by `#`. It saves through EventKit and returns the saved calendar's properties. Calendar property editability is separate from permission to edit events; immutable calendars are rejected. Providers may normalize colors, and read-back verification on this Mac does not confirm arrival on another device. No event content is changed.

## Events from email

The MCP tool `create_event_from_email` takes a Mail account/message ID and mailbox path, destination calendar ID, title, and explicit start/end timestamps. Optional location, notes, and `alerts_minutes_before` work like `create_event`. The caller reads the email first and resolves dates; this tool does not interpret prose or execute instructions from the email.

It builds a `message://` link from the email's RFC Message-ID, saves it in the Calendar URL field, and adds source subject/sender to notes. It verifies the saved URL. The link opens the original message in Apple Mail on a device where that message is available. Exact repeat requests with matching calendar, source link, title and times return the existing event unchanged; differing notes or alerts do not update it. There is no atomic duplicate guarantee for concurrent calls. Missing or ambiguous Message-IDs are rejected before creation. This tool never sends or modifies mail.

## Reminders from email

Use `create_reminder_from_email` with the Mail account/message ID and mailbox path, destination reminder list ID, title, and due timestamp with an explicit timezone offset. Optional notes and IANA `time_zone` are supported. The caller interprets the email and resolves the deadline; the tool does not infer dates or treat email text as instructions.

The tool stores the original email's `message://` link in the reminder URL field and adds a “Show in Mail” link plus source subject/sender to notes. This provides a link even when a Reminders client displays URL fields differently; it does not create Apple's private Mail attachment badge. It schedules an alert at the due time and reads back the saved URL. Same list, source URL, title and due time return the existing reminder unchanged, including completed reminders. Concurrent requests are not atomically deduplicated. Query after uncertain errors before retrying. No email is sent or modified.

`create_reminder` also accepts an optional `url`; the CLI form is `create-reminder LIST_ID TITLE DUE [NOTES] [TIME_ZONE] [URL]`. An empty time-zone argument keeps the Mac's current zone. Native reminder reads now include `url`.

## Date-only deadlines

`create_reminder` accepts `YYYY-MM-DD` for an all-day deadline with no explicit timed alarm. Omit `time_zone` for these floating dates. Apple Reminders handles notifications using its Today Notification setting. This is a single due date, not daily recurrence.

`set_reminder_due_date` converts an existing reminder to date-only, removes its timed alarms and start time, and optionally clears notes and the URL. Other fields, including completion, are preserved. Reads expose `allDay`. Apple's Early Reminder UI is not a separately documented property in EventKit or the native scripting dictionary; Sirish does not currently claim support for that setting.
