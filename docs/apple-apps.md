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

Compose drafts and saved Drafts mailbox messages are distinct objects. Query fresh compose IDs. Tools return an opaque `id` and a content `revision`; pass `expected_revision` when editing or sending to reject a changed draft. Subject edits change the opaque ID. Ordinary body edits rebuild the compose and return a new ID. Mail cannot reliably replace the body/attachments of a threaded compose, so those edits are refused before mutation; prepare a new reply to the original received message instead. Replies use Mail's native reply command; `reply_all=true` preserves the original To/CC participants, excluding your account. By default only the supplied body is included, with the parent Message-ID verified in the saved reply headers. Set `include_original=true` to append and verify the full received conversation as a plain-text quote. Original HTML styling is not reproduced. Reply threading does not require quoted history. Optional `attachments` accepts local file paths. Replying to a saved draft is refused because Mail can block on that operation.

Mail's JXA contents setter can silently ignore body updates. The fixed `mail-compose.applescript` helper reads the body from a temporary UTF-8 file with mode `0600`, receives literal ID/path arguments, creates and fills a native reply in one operation and opens its compose window through native scripting. The temporary body file is removed after the operation. It does not click controls or use Accessibility. Plain-text body replacement can remove rich formatting. Forwarding remains explicit plain-text composition; messages with attachments require exporting those files and creating a forwarding draft with explicit attachment paths.

Create, edit, read and reply results include `verification` from the saved message's MIME source: attachment names, byte counts, SHA-256 hashes, and reply headers. Sending also verifies the saved draft before requesting delivery. Attachment verification compares actual saved bytes with the selected source files, not with cached filenames. Ambiguous/missing drafts or mismatched attachment bytes raise an error; inspect the draft before retrying a mutation. Verification requires Mail to expose a saved Drafts mailbox for the account.

Original attachment source paths are cached locally in ignored `.runtime/draft-attachments.json`, mode `0600`. Bodies, addresses and credentials are not cached. Sources must remain available when rebuilding an ordinary draft body. `replace_attachments=true` replaces/clears attachments. Drafts created elsewhere can be refused when source paths are unknown; explicit replacement is available. Native attachment downloads and remote mailbox operations depend on the account/provider. Live iCloud mailbox deletion was refused; the tool reports errors without a UI fallback.

Deletion follows account settings and provider sync; no empty-trash or bulk-delete tool is provided. Saved copies of a compose draft may require a separate message deletion. Rules, account/password administration, S/MIME configuration, signatures and attachment editing inside received messages are not exposed.

## Contacts

Paginate/search people; read labeled emails, phones, URLs, postal addresses, birthday, organization, notes and groups; export vCard text; create/update/delete contacts; create/rename/delete groups; add/remove memberships.

Creation uses Contacts' default writable account. Updates are patches: omitted fields remain unchanged, empty strings clear text, and provided arrays replace the entire field. Empty arrays clear it. `birth_date` is a local calendar date (`YYYY-MM-DD`); null clears it. Account selection, photos, contact merging and complex relationship/social-profile editing are not exposed. Changes may sync to iCloud or another configured provider.

## Music

Read playback state; list/search the local library and playlists; read track metadata; play a selected track/playlist; pause/resume/stop/skip; set volume, mute, shuffle, repeat or seek; create/rename/delete ordinary user playlists; add/remove playlist tracks; change ratings/favorite/disliked status.

Persistent IDs identify tracks and playlists. Special, library, smart and Genius playlists cannot be edited/deleted. Removing a playlist track is scoped to that playlist, not the library. Global Apple Music catalog search, purchases, subscription management and file deletion are not exposed. Streaming/favorite support depends on the Music version and account. Playback commands may produce audio; query state afterward because streaming can start asynchronously.

## Validation

Unit tests cover argument boundaries, content-as-data transport, errors, annotations and draft revision checks. `tests/native-mail-contract.js` uses a fake Mail application and cannot send mail. `tests/check_mcp.py` performs a real MCP handshake and read-only checks on all six supported apps. `tests/check_native_apps.py` exercises temporary Notes, Contacts, Music playlist and Mail draft fixtures and removes them; it never sends email or plays music. Native provider-specific operations can remain unavailable even when the dictionary advertises them.

Mail attachments are inserted as one native batch against a single content reference, so adding another file does not replace earlier files. New drafts, replacement drafts, and native replies use this path. Saved MIME verification checks every requested filename and its decoded bytes before reporting success or allowing a send.
