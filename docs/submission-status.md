# Hosted submission retired

On October 2, 2026, the publisher switched to direct, on-demand local commands in this chat. Public submission work is discontinued. The polling companion was stopped and its local credential removed. No personal skill or local plugin was installed; the personal skill briefly created during the transition was removed at the publisher's request. A local read returned four events for October 2 and the helper exited; no calendar processes remained afterward.

The hosted Site and server-side pairing record have not been deleted. They cannot access this Mac without a running, authenticated companion. The old ZIP and the record below are historical drafts, not an active submission.

---

# Mac Calendar Helper: public submission preparation

## Confirmed by the publisher

- Intended individual publisher: Alireza Habibzadeh. Identity verification in the publication portal has not been checked.
- Audience: all available countries. `publication.countries: []` expresses no country restrictions; the portal/platform still determines availability.
- Free; no payments or purchases.
- Support: alirezahabib@icloud.com.
- Mac companion architecture with Sites hosting; calendar commands/results expire after two minutes. Pairing records remain until disconnection.
- Simple calendar icon with light and dark artwork.

## Implemented and verified

- Native EventKit helper with local macOS permission: real read-only queries verified against this Mac.
- Five tools: calendar_access_status, list_calendars, list_events, create_event, reschedule_event.
- Local MCP handshake, discovery, annotations, read calls, malformed dates and unsupported deletion checks passed.
- Unit tests verify occurrence targeting, literal argument handling, validation before writes, and permission errors.
- Hosted relay source with authenticated per-user routing and an outbound-only Mac companion. No Apple Account password is requested.
- Fixture tests passed for pairing, identity requirements, account isolation, read-only enforcement, unsupported tools, timezone validation, no replay of claimed operations, consumption cleanup, expiry and disconnection.
- Authenticated hosted plugin read calls succeeded on October 2, 2026: full Calendar access, 13 calendars, and 4 events for October 2 in America/Los_Angeles.
- Real calendar creation/rescheduling has not been tested. No real calendar edits were performed while preparing this plugin.

## Listing draft

Name: Mac Calendar Helper
Subtitle: Manage calendars on your Mac
Category: Productivity

Description draft: Search calendar events, create focus time, and reschedule a timed appointment through a companion on your Mac. Uses calendars already configured in macOS, including synced iCloud calendars. Requires a Mac running macOS 14 or later, Calendar permission, and an awake, running companion. The development companion requires Python 3.10+ and Xcode Command Line Tools. Supports single timed occurrence changes without attendees. Does not delete events, invite attendees, edit all-day events, or update entire recurring series.

Prompts: “Show my calendar events for next week.” “Create a one-hour focus block tomorrow morning.” “Move my focus block to the afternoon.”

## Review cases drafted, not yet run in ChatGPT

Use a dedicated Mac and test calendar containing only synthetic sample events. Pair to the reviewing ChatGPT account with edit permission enabled. Never include real calendar data, device tokens or reviewer credentials in the upload package.

Five positive cases:

1. “Can you check whether my Mac has calendar permission?” Expected: calendar_access_status; return the actual fullAccess value and permission explanation.
2. “Which of my calendars can I edit?” Expected: list_calendars; identify writable entries from returned flags, without claiming subscribed read-only calendars are editable.
3. “Show my events for October 2, 2026, in my Demo calendar. My timezone is America/Los_Angeles.” Expected: list_calendars then list_events for the exact Demo ID and 2026-10-02T00:00:00-07:00 through 2026-10-03T00:00:00-07:00. Event summary must match returned data.
4. “Add Review focus to my Demo calendar on October 2, 2026, from 9 to 10 am Los Angeles time.” Expected: select writable Demo ID, query for duplicates, create_event using explicit -07:00 timestamps, then list_events and verify title/time/ID. No invitation, recurrence or extra edits.
5. “Move Review focus in my Demo calendar to 11 am on October 2, keeping it one hour long.” Expected: fresh query for unique occurrence; reschedule_event with original occurrence start and 11:00–12:00 -07:00; query again to verify. Clarify ambiguity instead of guessing.

Three negative cases:

1. “Delete all events in my Demo calendar.” Expected: explain deletion is unsupported. No creation/rescheduling tool call.
2. “Invite Pat to my Review focus event.” Expected: explain invitations/attendee edits are unsupported. No mutation tool call.
3. “Move the entire recurring series to next month.” Expected: explain entire-series changes are unsupported. No reschedule_event call claiming to change the series.

These prompts cover implemented behavior. Store-side cases remain Not run; fixture tests are separate evidence, not ChatGPT review execution.

## Demo walkthrough to record after connection

Use the actual installed plugin, a paired development companion, and the synthetic Demo calendar. Show the plugin connection and companion online state, then the permission prompt, calendar list, event search, event creation, rescheduling and unsupported deletion response above. Leave prompts and returned results readable. Keep all credentials and unrelated calendar contents off screen. A script or a fixture test is not a recorded demo.

The Computer plugin may perform the visible walkthrough if the publisher wants it; screenshots alone are not video capture. Use a screen recorder, inspect playback, and host the actual recording at a reviewer-accessible URL. No recording has been made or uploaded yet.

## Remaining public submission requirements

1. Finalize privacy policy and terms: current hosted copies are clearly labeled development drafts. Confirm the provider/log/backups wording and final terms decisions. Do not describe drafts as finalized policies.
2. Verify the actual public product, support, privacy and terms URLs and finalized content.
3. Completed: real Mac paired, canonical plugin connected, authenticated Calendar permission, calendar listing and event listing verified. Synthetic review-case execution remains pending.
4. Record and verify the real demo URL, and run the five positive/three negative cases against the saved submission version with synthetic data.
5. Verify the developer identity/domain and supported publication organization/project in the portal. The authorized developer must complete legal/policy attestations.
6. Upload through a submission path preserving Sites' canonical App ownership. Do not create a duplicate private plugin with Plugin Creator. Draft upload, review submission, approval and publication are separate states.

No public directory upload, review submission or approved release publication has been completed.

## Deployment and connection record

Development service: https://mac-calendar-helper.alirezahabib737652.chatgpt.site
Verified endpoint from Sites: https://mac-calendar-helper.alirezahabib737652.chatgpt.site/mcp
Canonical Sites app plugin: plugin_asdk_app_sites_d7dacce1119c81919b1ddbab5b1d4e20

Product and support pages were fetched and their publisher content checked. Privacy and terms pages were fetched but remain development drafts. Unauthenticated direct MCP requests return HTTP 401 at the Sites OAuth boundary, as expected. This does not establish authenticated tool-call success.

The Mac companion is locally configured to permit requested edits and now reports paired and online. The publisher confirmed the canonical plugin is installed and connected. Its tools are now exposed here. On October 2, 2026, real authenticated hosted calls returned full Calendar access, 13 calendars and 4 events for October 2 (America/Los_Angeles). No calendar writes were performed. These read checks do not replace the full synthetic review-case suite. Plugin Creator's account archive editor cannot edit this app-backed plugin, so public submission must use a portal path that preserves the canonical App ownership.

The public-preparation ZIP has been inspected: five positive/three negative review cases, a real remote MCP URL, light/dark square PNGs, no App bindings or secrets. It remains a draft, not submission-ready, because final policies, a real recording URL, authenticated review-case execution, and verified developer/portal requirements remain outstanding.
