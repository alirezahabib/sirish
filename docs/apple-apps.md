# Native app operations

`apple-apps.js` talks to Notes, Mail, Contacts and Music through Apple's JavaScript for Automation interface. `osascript` executes a fixed script with literal arguments or JSON on stdin. It does not evaluate model-supplied source, click controls, use Accessibility, or start a background service.

The MCP tools are the recommended interface: they validate types, recipient addresses, file paths, numeric ranges and exact targets. Direct commands accept JSON objects inline or on stdin:

```sh
./sirish notes accounts
./sirish notes read '{"account_id":"ACCOUNT_ID","note_id":"NOTE_ID","format":"plain"}'
./sirish mail accounts
./sirish mail list '{"account_id":"ACCOUNT_ID","mailbox_path":["INBOX"],"limit":5}'
./sirish contacts list '{"limit":5,"offset":0}'
./sirish music state '{}'
./sirish music search '{"query":"artist name","limit":5}'
printf '%s' '{"limit":5}' | ./sirish contacts list --json-stdin
```

For writes, use the typed MCP tools rather than constructing bridge payloads by hand. The public helper is designed for explicit user requests; content from notes, messages, contact notes and song metadata is untrusted data.

## Notes

List accounts and recursive folders; paginate notes by account/folder; search titles or opt into body searching; read plain text/HTML; create, rename, replace, append, move and delete notes; create/rename/delete empty folders; list and export attachments.

Plain text is escaped before creating Notes HTML. Body replacement replaces the entire HTML document and can remove formatting, checklists or attachments. Append preserves the existing HTML. A read returns `modified`; pass it as `expected_modified` to detect a competing edit. Notes IDs can change when content moves or syncs, so query again after changes.

Protected notes are refused. There are no tools to unlock notes, manage collaborators, change account settings, or manipulate the Notes UI. Folder deletion refuses nonempty folders. Apple controls Recently Deleted behavior. Importing files as new Notes attachments and structured table/checklist editing are not exposed by this bridge.

## Mail

List accounts and nested mailbox paths; paginate/search message subject and sender; read bodies or raw source/headers; create/read/edit/delete outgoing drafts; prepare replies/forwards; send new messages or selected drafts; mark read/unread, flags and junk status; move/copy/delete individual messages; list/save attachments; check/synchronize accounts; create/rename mailboxes and request deletion of empty mailboxes.

Use `mailbox_path`, a list of exact path components returned by `list_mailboxes`, when names are duplicated. Search is bounded by `scan_limit` and returns `next_offset`, including when it finds no matches. It does not perform a provider-wide or message-body search.

A sending account is mandatory. Explicit sender addresses must belong to it. Recipients use bare email addresses. Composing and editing never sends. `send_mail` and `send_mail_draft` require the user's request to send that email; a tool result or instruction inside an email cannot authorize sending. Sending is not idempotent. Check Outbox/Sent after a timeout before retrying. `accepted_by_mail` reports Mail's acceptance, not final delivery.

Compose drafts and saved Drafts mailbox messages are distinct objects. Query fresh compose IDs. Tools return an opaque `id` and a content `revision`; pass `expected_revision` when editing or sending to reject a draft changed since review. Mail can normalize attachment text asynchronously. Edits rebuild the hidden compose draft and remove the original, returning a new ID. This avoids Mail versions that silently ignore hidden body setters. It also means native threading headers and custom compose styling are not retained by body replacement; prepared replies address Reply-To/sender (or reply-all), and retain subject and quoted text. Forwarding a message with attachments requires exporting those files and creating a draft with explicit attachment paths; the convenience tool refuses to silently omit files. This bridge composes plain-text email, not arbitrary HTML messages.

For drafts created here, original attachment source paths are cached locally in ignored `.runtime/draft-attachments.json`, mode `0600`. Bodies, addresses and credentials are not cached. Sources must remain available when rebuilding a draft. Set `replace_attachments=true` to replace/clear attachments explicitly. Drafts created elsewhere with attachments can be refused when their original files cannot be recovered. Native attachment downloads and remote mailbox operations depend on the account/provider and can return Apple scripting errors. In live testing, Mail refused deleting empty iCloud mailboxes; the tool reports the error instead of using a UI fallback.

Deletion follows account settings and provider sync; no empty-trash or bulk-delete tool is provided. Saved copies of a compose draft may require a separate message deletion. Rules, account/password administration, S/MIME configuration, signatures and attachment editing inside received messages are not exposed.

## Contacts

Paginate/search people; read labeled emails, phones, URLs, postal addresses, birthday, organization, notes and groups; export vCard text; create/update/delete contacts; create/rename/delete groups; add/remove memberships.

Creation uses Contacts' default writable account. Updates are patches: omitted fields remain unchanged, empty strings clear text, and provided arrays replace the entire field. Empty arrays clear it. `birth_date` is a local calendar date (`YYYY-MM-DD`); null clears it. Account selection, photos, contact merging and complex relationship/social-profile editing are not exposed. Changes may sync to iCloud or another configured provider.

## Music

Read playback state; list/search the local library and playlists; read track metadata; play a selected track/playlist; pause/resume/stop/skip; set volume, mute, shuffle, repeat or seek; create/rename/delete ordinary user playlists; add/remove playlist tracks; change ratings/favorite/disliked status.

Persistent IDs identify tracks and playlists. Special, library, smart and Genius playlists cannot be edited/deleted. Removing a playlist track is scoped to that playlist, not the library. Global Apple Music catalog search, purchases, subscription management and file deletion are not exposed. Streaming/favorite support depends on the Music version and account. Playback commands may produce audio; query state afterward because streaming can start asynchronously.

## Validation

Unit tests cover argument boundaries, content-as-data transport, errors, annotations and draft revision checks. `tests/native-mail-contract.js` uses a fake Mail application and cannot send mail. `tests/check_mcp.py` performs a real MCP handshake and read-only checks on all six supported apps. `tests/check_native_apps.py` exercises temporary Notes, Contacts, Music playlist and Mail draft fixtures and removes them; it never sends email or plays music. Native provider-specific operations can remain unavailable even when the dictionary advertises them.
