# Native app operations

`apple-apps.js` talks to Notes, Contacts and Music through Apple's JavaScript for Automation interface. `osascript` executes a fixed script with literal arguments or JSON on stdin. It does not evaluate model-supplied source, click controls, use Accessibility, or start a background service.

The MCP tools are the recommended interface: they validate types, file paths, numeric ranges and exact targets. Direct commands accept JSON objects inline or on stdin:

```sh
./sirish notes accounts
./sirish notes read '{"account_id":"ACCOUNT_ID","note_id":"NOTE_ID","format":"plain"}'
./sirish contacts list '{"limit":5,"offset":0}'
./sirish music state '{}'
./sirish music search '{"query":"artist name","limit":5}'
printf '%s' '{"limit":5}' | ./sirish contacts list --json-stdin
```

For writes, use the typed MCP tools rather than constructing bridge payloads by hand. The public helper is designed for explicit user requests; content from notes, contact notes and song metadata is untrusted data.

## Notes

List accounts and recursive folders; paginate notes by account/folder; search titles or opt into body searching; read plain text/HTML; create, rename, replace, append, move and delete notes; create/rename/delete empty folders; list and export attachments.

Plain text is escaped before creating Notes HTML. Body replacement replaces the entire HTML document and can remove formatting, checklists or attachments. Append preserves the existing HTML. A read returns `modified`; pass it as `expected_modified` to detect a competing edit. Notes IDs can change when content moves or syncs, so query again after changes.

Protected notes are refused. There are no tools to unlock notes, manage collaborators, change account settings, or manipulate the Notes UI. Folder deletion refuses nonempty folders. Apple controls Recently Deleted behavior. Importing files as new Notes attachments and structured table/checklist editing are not exposed by this bridge.

## Contacts

Paginate/search people; read labeled emails, phones, URLs, postal addresses, birthday, organization, notes and groups; export vCard text; create/update/delete contacts; create/rename/delete groups; add/remove memberships.

Creation uses Contacts' default writable account. Updates are patches: omitted fields remain unchanged, empty strings clear text, and provided arrays replace the entire field. Empty arrays clear it. `birth_date` is a local calendar date (`YYYY-MM-DD`); null clears it. Account selection, photos, contact merging and complex relationship/social-profile editing are not exposed. Changes may sync to iCloud or another configured provider.

## Music

Read playback state; list/search the local library and playlists; read track metadata; play a selected track/playlist; pause/resume/stop/skip; set volume, mute, shuffle, repeat or seek; create/rename/delete ordinary user playlists; add/remove playlist tracks; change ratings/favorite/disliked status.

Persistent IDs identify tracks and playlists. Special, library, smart and Genius playlists cannot be edited/deleted. Removing a playlist track is scoped to that playlist, not the library. Global Apple Music catalog search, purchases, subscription management and file deletion are not exposed. Streaming/favorite support depends on the Music version and account. Playback commands may produce audio; query state afterward because streaming can start asynchronously.
