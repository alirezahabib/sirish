# Notes and Mail access

From the project root, run `./apple-apps` on demand. It uses Apple's native JavaScript for Automation interface through `osascript`, returns JSON, and exits. It does not click app controls, use Accessibility, start a polling helper, or send data to a hosted relay. macOS Automation permission may be requested. Requested results can be read by the AI conversation; Apple account sync remains managed by macOS.

```sh
./apple-apps notes accounts
./apple-apps notes folders ACCOUNT_ID
./apple-apps notes list ACCOUNT_ID 10
./apple-apps notes read ACCOUNT_ID NOTE_ID plain
./apple-apps notes read ACCOUNT_ID NOTE_ID html
./apple-apps mail accounts
./apple-apps mail mailboxes ACCOUNT_ID
./apple-apps mail list ACCOUNT_ID MAILBOX_NAME 5
./apple-apps mail read ACCOUNT_ID MAILBOX_NAME MESSAGE_ID
```

Use returned IDs and exact mailbox names. Lists are bounded to 1–50 items in native app order. Notes are queried within an account to avoid mistaking an unloaded application-wide collection for an empty iCloud account. Counts reflect what the local app currently exposes and can change while it syncs. Mail lists return metadata; message bodies are read only by an explicit `read` command. Mailbox selection currently covers the account's directly exposed mailboxes.

The saved helper is read-only: it does not send mail, mark messages read, delete content, or edit notes. Native Notes creation/editing can be added for a requested task. Locked notes are not unlocked by this script.
