# Calendar and Reminders commands

Sirish's Calendar and Reminders commands call the native EventKit binary and exit when the requested operation finishes. Build with `./build.sh` or `./setup.sh`. macOS requires separate Calendar and Reminders permissions.

```sh
./sirish calendar status
./sirish calendar calendars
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
