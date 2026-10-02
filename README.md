# Local Calendar Helper

Runs on demand through Apple's EventKit API to access calendars configured on this Mac. Each command returns JSON and exits. No background companion, polling service, network listener, hosted calendar relay, or pairing is required. The previously running cloud companion has been stopped and its local credential removed.

Calendar requests execute locally. Requested event details may enter your Codex/ChatGPT conversation, which the publisher permits. Existing iCloud calendar sync is still handled by macOS and Apple. This does not mean the AI model or iCloud sync runs offline.

Requires macOS 14 or later and Xcode Command Line Tools. Build with `./build.sh`. The direct helper needs neither Python nor the MCP SDK. Calendar access is already granted on the publisher's Mac; a new installation may prompt for permission.

## Use in this chat

Ask for a calendar read or edit in this existing local Codex chat. The assistant calls `/Users/alireza/Projects/calendar-helper/calendar-helper` directly for that request and lets it exit. No personal skill or new plugin connection is installed. A cloud-only chat cannot invoke a local Mac command directly.

## Commands

```sh
./calendar-helper status
./calendar-helper calendars
./calendar-helper events 2026-10-02T00:00:00-07:00 2026-10-03T00:00:00-07:00
./calendar-helper create CALENDAR_ID 'Focus time' 2026-10-02T09:00:00-07:00 2026-10-02T10:00:00-07:00
./calendar-helper update EVENT_ID ORIGINAL_START 2026-10-02T11:00:00-07:00 2026-10-02T12:00:00-07:00
```

List calendars and query a narrow event range before changing anything. Event creation requires a writable calendar. Dates should include timezone offsets, and query ends are exclusive. Updates affect one timed occurrence without attendees, using its fresh ID and original start. Deletion, invitations, all-day edits and entire-series edits are unsupported. Verify after a change. Check for duplicates before retrying an uncertain creation.

## Retained development sources

`server.py`, `start-mcp.sh` and `setup-plugin.sh` retain the optional local MCP implementation for explicit development use; it is not installed as a persistent service. `cloud/` and `companion.py` retain the previous hosted experiment's source. Keeping source files does not run them. The hosted Site and its server-side pairing record have not been deleted; the removed local credential and stopped companion prevent it from accessing this Mac. Use **Disconnect my Mac** on the old connection page to remove the server-side pairing as well.

Public store submission is no longer being pursued for this setup. The existing submission ZIP is a historical draft of the hosted experiment.
