# Calendar and Reminders commands

The `calendar-helper` command calls the native EventKit binary and exits when the requested operation finishes. Build with `./build.sh` or `./setup.sh`. macOS requires separate Calendar and Reminders permissions.

```sh
./calendar-helper status
./calendar-helper calendars
./calendar-helper events START END [CALENDAR_ID]
./calendar-helper create CALENDAR_ID TITLE START END [LOCATION] [NOTES]
./calendar-helper update EVENT_ID ORIGINAL_START START END [TITLE]
./calendar-helper reminders-status
./calendar-helper reminder-lists
./calendar-helper reminders LIST_ID
./calendar-helper create-reminder LIST_ID TITLE DUE [NOTES] [TIME_ZONE]
./calendar-helper rename-reminder LIST_ID REMINDER_ID TITLE [NOTES]
```

Use explicit timezone offsets. Calendar queries have an exclusive end and a maximum range of 366 days. Select actual writable calendar/list IDs. Query fresh IDs before a change and verify the result afterward. Calendar creation can create duplicates; query before retrying an uncertain save. Reminders suppress an exact repeat matching list, title, due time and notes.

Calendar updates target one timed occurrence without attendees. Calendar deletion, invitations, all-day edits and entire recurring-series edits are unsupported. Reminders list reads include completed items. Their section and subtask metadata is not exposed by EventKit; this project does not use UI automation as a fallback. A timed reminder gets an alert at the due time. Title/notes editing preserves its due time and alert; omit NOTES to preserve it, or pass an empty string to clear it.
