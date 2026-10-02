# Mac Calendar Helper relay

Sites-hosted development connection for the Mac companion. The Worker exposes a stateless HTTP MCP endpoint, an account pairing page, token-authenticated outbound companion polling, and product/support/draft-policy pages. Sites supplies authenticated user identity; the Worker scopes every calendar job to that user's paired Mac.

`db/schema.ts` defines device pairing and short-lived jobs. Drizzle-generated migrations are applied by Sites before deployment. Paired device tokens and codes are hashed. Event results are removed after consumption; jobs expire after two minutes and are cleaned on subsequent service activity. Disconnecting revokes the device and removes pending jobs.

Source-build companion downloads and both icons are embedded into the Worker by `scripts/build.mjs`. `assets/companion.zip` must be regenerated whenever companion/helper source changes. Dependencies are needed only for migration generation; the Worker has no runtime package imports.

Local build: `node scripts/build.mjs`, then `node scripts/validate-artifact.mjs`. Fixture test: `node scripts/test-relay.mjs` (requires a Node version supporting node:sqlite). These fixtures do not access or change real calendars. Preserve applied Drizzle migrations and append new migrations for schema changes.

The Sites deployment checkout is kept separately under the Codex task's work directory; this folder is the GitHub source copy. Synchronize source changes into the active Sites checkout and use the Sites workflow's source push, archive, save and deploy steps. Do not recreate the registered project or create a duplicate App/plugin.

This is a development release, not a public directory publication. The public policy and terms pages are drafts. See the project-level submission preparation record for outstanding review materials and verification.
