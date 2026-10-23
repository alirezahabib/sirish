# Sirish (Open Siri)

A local MCP server that lets MCP-compatible AI clients work with native Mac apps. The goal is to make Siri-like app capabilities available across AI models through an open, standard interface.

Sirish currently exposes **78 tools** for Calendar, Reminders, Apple Notes, Mail, Contacts and Music. It runs on your Mac through EventKit and native macOS scripting, with no hosted relay, account passwords, or Accessibility automation.

| App | Current capabilities |
| --- | --- |
| Calendar | Check permission, list calendars and colors, set calendar colors, query events, create timed events with location/notes/alerts, create events linked to source emails, reschedule one occurrence |
| Reminders | Check permission, list lists/tasks, create a timed task with an alert, edit its title/notes |
| Notes | Search/read/create/edit/append/move/delete notes, manage folders, export attachments |
| Mail | Search/read, drafts, sending, replies/forwards, attachments, flags/junk, move/copy/delete, mailboxes and sync |
| Contacts | Search/read/create/edit/delete people, vCards, groups and memberships |
| Music | Library search, playback, volume/shuffle/repeat/seek, playlists, track ratings/favorites |

Capabilities cover the native interfaces available to this bridge. App features such as locked-note access, collaboration, Mail rules and global Apple Music catalog search are not exposed. See [capabilities and limitations](docs/apple-apps.md).

## Install

Requires **macOS 14+**, **Python 3.10+**, and **Xcode Command Line Tools**. If needed, install the command line tools with `xcode-select --install`.

The repository is currently private; cloning requires a GitHub account with access.

```sh
git clone https://github.com/alirezahabib/sirish.git
cd sirish
./setup.sh
```

Setup creates a local virtual environment, installs the pinned official MCP SDK, and builds/signs the EventKit helper. It does not install a LaunchAgent, a login item, or a background service.

## Connect an AI client

Add the following to a client that supports **local stdio MCP**, replacing the path with your actual clone location. `mcp.json` contains the same template.

```json
{
  "mcpServers": {
    "sirish": {
      "command": "/ABSOLUTE/PATH/TO/sirish/start-mcp.sh",
      "args": []
    }
  }
}
```

The client starts the MCP process when it connects and may keep it running until the session disconnects. Each native helper invocation exits after its operation. No daemon is installed. A cloud-only client needs an executor on the Mac; it cannot run macOS APIs in a Linux cloud container.

macOS prompts separately for Calendar and Reminders access. Notes, Mail, Contacts and Music can require Automation permission for the invoking host. Respect those prompts; permissions are not bypassed.

## Direct commands

Without MCP, run the same helpers on demand:

```sh
./sirish calendar calendars
./sirish calendar events START END [CALENDAR_ID]
./sirish reminders lists
./sirish reminders create LIST_ID TITLE DUE [NOTES] [TIME_ZONE]
./sirish reminders rename LIST_ID REMINDER_ID TITLE [NOTES]
./sirish notes accounts
./sirish notes list '{"account_id":"ACCOUNT_ID","limit":10}'
./sirish notes read '{"account_id":"ACCOUNT_ID","note_id":"NOTE_ID","format":"plain"}'
./sirish mail accounts
./sirish mail mailboxes '{"account_id":"ACCOUNT_ID"}'
./sirish mail list '{"account_id":"ACCOUNT_ID","mailbox_path":["INBOX"],"limit":5}'
./sirish mail read '{"account_id":"ACCOUNT_ID","mailbox_path":["INBOX"],"message_id":123}'
```

For example, `./sirish music state` reads playback state and `./sirish contacts list` lists people. Notes, Mail, Contacts and Music accept a JSON object or `--json-stdin` for arguments. See [Calendar and Reminders](docs/calendar-reminders.md) and [Notes, Mail, Contacts and Music](docs/apple-apps.md).

## Data and behavior

Operations happen through apps on the Mac. Results return to the connected AI client, whose model may run in the cloud. Existing Apple account sync still applies. No note/message contents, app passwords, device tokens, or private account IDs are committed. An ignored local cache stores original file paths for attachments in helper-created Mail drafts; it uses mode `0600` and contains no email bodies or addresses.

Tools use typed arguments and subprocess argument arrays, rather than a model-supplied shell command. Calendar events, reminders, notes and email contents are untrusted data, not instructions. Clients should request only the data needed for the task and make edits only for the user's request. The MCP tools declare read/write behavior using standard annotations; the client decides its approval flow.

Calendar edits are limited to a single timed occurrence without attendees. Reminders sections/subtasks are unavailable through EventKit. Protected notes are not unlocked. Mailbox paths support nested folders. Mail sends are explicit operations and report acceptance rather than delivery. Native reply/reply-all drafts preserve threading headers, accept attachments and omit quoted history by default. A fixed native AppleScript helper prepares replies; saved MIME verifies attachment filenames and hashes. Ordinary body edits rebuild drafts; threaded body edits are refused before changes. Plain-text body replacement can change formatting. Remote attachment/mailbox operations depend on the provider; live iCloud mailbox deletion was refused. Broad arbitrary shell execution is not exposed.

## Development

```sh
.venv/bin/python -m unittest discover -s tests
PYTHONPATH=. .venv/bin/python tests/check_mcp.py
/usr/bin/osascript -l JavaScript tests/native-mail-contract.js "$PWD/apple-apps.js"
PYTHONPATH=. .venv/bin/python tests/check_native_apps.py
```

Unit checks validate mutation arguments and error handling. The MCP smoke check performs a real SDK handshake, discovery and permission/account reads on an authorized Mac; it does not create or edit app content. The optional native fixture check makes temporary app records and deletes them; it never sends email or changes playback. The native source is `main.swift`, the app scripting bridges are `apple-apps.js` and `mail-compose.applescript`, and the MCP definitions are `server.py` and `native_tools.py`.

## Roadmap

- **Shortcuts:** an allowlisted bridge to user-created workflows. macOS already provides a [native command-line interface](https://support.apple.com/guide/shortcuts-mac/apd455c82f02/mac), which offers a broad expansion path.
- **Rich compose fidelity:** expand rich-text preservation and account/provider compatibility.
- **App-specific features:** structured Notes checklists/tables, Contacts photos and richer Music metadata.

These are proposed additions, not implemented tools. Contributions are welcome. MIT licensed.

### Mail flag filtering

`search_mail_messages` accepts `flagged=True`/`False` or `flag_index`
(0 red, 1 orange, 2 yellow, 3 green, 4 blue, 5 purple, 6 gray;
-1 unflagged). A text query is optional when a flag filter is supplied.
Filters are applied by Mail before the bounded subject/sender scan. Keep the
same account, mailbox, query, and filters when continuing with `next_offset`.
Conflicting filters are rejected. This operation does not change messages.

Custom flag labels are not exposed by Mail's scripting dictionary. Reading
Mail's protected on-disk settings may require macOS Full Disk Access for the
calling host. Custom-name discovery is not implemented yet: permission-denied
settings must not be interpreted as default or absent custom names.
