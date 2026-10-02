import { sqliteTable, text, integer, uniqueIndex, index } from 'drizzle-orm/sqlite-core';
export const devices = sqliteTable('devices', {
  tokenHash: text('token_hash').primaryKey(),
  codeHash: text('code_hash').notNull().unique(),
  owner: text('owner'),
  created: integer('created').notNull(),
  lastSeen: integer('last_seen').notNull().default(0),
  writable: integer('writable').notNull().default(0),
}, t => [uniqueIndex('devices_owner').on(t.owner)]);
export const jobs = sqliteTable('jobs', {
  id: text('id').primaryKey(),
  owner: text('owner').notNull(),
  tool: text('tool').notNull(),
  arguments: text('arguments').notNull(),
  state: text('state').notNull().default('queued'),
  result: text('result'),
  expires: integer('expires').notNull(),
}, t => [uniqueIndex('jobs_owner').on(t.owner), index('jobs_expires').on(t.expires)]);
