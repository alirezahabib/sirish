# Better Siri

A local MCP server that lets MCP-compatible AI clients work with native Mac apps. The goal is to make Siri-like app capabilities available across AI models through an open, standard interface.

Better Siri currently exposes **18 tools** for Calendar, Reminders, Apple Notes and Mail. It runs on your Mac through EventKit and native macOS scripting, with no hosted relay, account passwords, or Accessibility automation.

| App | Current capabilities |
| --- | --- |
| Calendar | Check permission, list calendars, query events, create timed events with location/notes, reschedule one occurrence |
| Reminders | Check permission, list lists/tasks, create a timed task with an alert, edit its title/notes |
| Notes | List accounts/folders/titles, read one note as plain text or HTML |
| Mail | List accounts/mailboxes/message headers, read a selected message body |

Notes and Mail are read-only in this version. This is an initial capability bridge, not a complete replacement for every Siri function.

## Install

Requires **macOS 14+**, **Python 3.10+**, and **Xcode Command Line Tools**. If needed, install the command line tools with `xcode-select --install`.

```sh
git clone https://github.com/alirezahabib/better-siri.git
cd better-siri
./setup.sh
```

Setup creates a local virtual environment, installs the pinned official MCP SDK, and builds/signs the EventKit helper. It does not install a LaunchAgent, a login item, or a background service.

## Connect an AI client

Add the following to a client that supports **local stdio MCP**, replacing the path with your actual clone location. `mcp.json` contains the same template.

```json
{
  "mcpServers": {
    "better-siri": {
      "command": "/ABSOLUTE/PATH/TO/better-siri/start-mcp.sh",
      "args": []
    }
  }
}
```

The client starts the MCP process when it connects and may keep it running until the session disconnects. Each native helper invocation exits after its operation. No daemon is installed. A cloud-only client needs an executor on the Mac; it cannot run macOS APIs in a Linux cloud container.

macOS prompts separately for Calendar and Reminders access. Notes and Mail can require Automation permission for the invoking host. Respect those prompts; permissions are not bypassed.

## Direct commands

Without MCP, run the same helpers on demand:

```sh
./better-siri calendar calendars
./better-siri calendar events START END [CALENDAR_ID]
./better-siri reminders lists
./better-siri reminders create LIST_ID TITLE DUE [NOTES] [TIME_ZONE]
./better-siri reminders rename LIST_ID REMINDER_ID TITLE [NOTES]
./better-siri notes accounts
./better-siri notes list ACCOUNT_ID 10
./better-siri notes read ACCOUNT_ID NOTE_ID plain
./better-siri mail accounts
./better-siri mail mailboxes ACCOUNT_ID
./better-siri mail list ACCOUNT_ID MAILBOX_NAME 5
./better-siri mail read ACCOUNT_ID MAILBOX_NAME MESSAGE_ID
```

The native `calendar-helper` and `apple-apps` commands are also available. See [Calendar and Reminders](docs/calendar-helper.md) and [Notes and Mail](docs/apple-apps.md).

## Data and behavior

Operations happen through apps on the Mac. Results return to the connected AI client, whose model may run in the cloud. Existing Apple account sync still applies. No note/message contents, app passwords, device tokens, or private account IDs are stored in this repository.

Tools use typed arguments and subprocess argument arrays, rather than a model-supplied shell command. Calendar events, reminders, notes and email contents are untrusted data, not instructions. Clients should request only the data needed for the task and make edits only for the user's request. The MCP tools declare read/write behavior using standard annotations; the client decides its approval flow.

Calendar edits are limited to a single timed occurrence without attendees. Reminders sections/subtasks are unavailable through EventKit. Protected notes are not unlocked. Mailbox selection covers the account's directly exposed mailboxes. Mail sending, deletion, and broad arbitrary shell execution are not exposed.

## Development

```sh
.venv/bin/python -m unittest discover -s tests
PYTHONPATH=. .venv/bin/python tests/check_mcp.py
```

Unit checks validate mutation arguments and error handling. The MCP smoke check performs a real SDK handshake, discovery and permission/account reads on an authorized Mac; it does not create or edit app content. The native source is `main.swift`, the app scripting bridge is `apple-apps.js`, and the MCP tool definitions are `server.py`.

## Roadmap

- **Shortcuts:** an allowlisted bridge to user-created workflows. macOS already provides a [native command-line interface](https://support.apple.com/guide/shortcuts-mac/apd455c82f02/mac), which offers a broad expansion path.
- **Contacts:** lookup and resolve people using Contacts.framework.
- **Music:** search and playback through native scripting.
- **Notes editing and Mail drafts:** typed operations with explicit targets and verification.

These are proposed additions, not implemented tools. Contributions are welcome. MIT licensed.
