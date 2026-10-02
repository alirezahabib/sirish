# Local Calendar Helper

Uses Apple's EventKit API to access calendars configured on this Mac. iCloud calendars are accessed through macOS's existing account and sync setup; no Apple Account password is needed by this helper.

Requires macOS 14 or later and Xcode Command Line Tools (`xcode-select --install`). After cloning, run `./build.sh`, then `./calendar-helper help` for commands. The first read asks macOS for full Calendar access because Apple requires full access to read existing events. If denied, enable access for Calendar Helper or its host under System Settings → Privacy & Security → Calendars.

Commands return JSON with calendar and event identifiers. List calendars, then query a short event range before changing an event. Date-only inputs mean local midnight; timestamps require an explicit timezone. Queries use an exclusive end boundary. Read-only subscribed calendars cannot be edited. Updates require the original occurrence start from the event query and affect one occurrence and currently support timed events without attendees. The helper does not delete events.

Examples:

```sh
./calendar-helper calendars
./calendar-helper events 2026-10-01 2026-10-08
./calendar-helper create CALENDAR_ID 'Focus time' 2026-10-02T09:00:00-07:00 2026-10-02T10:00:00-07:00
./calendar-helper update EVENT_ID 2026-10-02T09:00:00-07:00 2026-10-02T11:00:00-07:00 2026-10-02T12:00:00-07:00
```

For future Codex chats, provide this folder's path and ask Codex to use the helper. No MCP connection has been installed. Only make changes explicitly requested by the user; query events again after a change to verify the saved result. Event identifiers may change after sync or recurrence edits, so refresh the query when needed. Creating the same event twice creates two events; check for existing events before retrying a create.

Source is in `main.swift`. `Info.plist` declares calendar access usage descriptions, and `build.sh` builds and signs the local app. Compiled apps are excluded from Git; rebuild locally after cloning. Rebuilding or relocating the app may cause macOS to request permission again.
