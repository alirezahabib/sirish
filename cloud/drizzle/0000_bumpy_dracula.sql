CREATE TABLE `devices` (
	`token_hash` text PRIMARY KEY NOT NULL,
	`code_hash` text NOT NULL,
	`owner` text,
	`created` integer NOT NULL,
	`last_seen` integer DEFAULT 0 NOT NULL,
	`writable` integer DEFAULT 0 NOT NULL
);
--> statement-breakpoint
CREATE UNIQUE INDEX `devices_code_hash_unique` ON `devices` (`code_hash`);--> statement-breakpoint
CREATE UNIQUE INDEX `devices_owner` ON `devices` (`owner`);--> statement-breakpoint
CREATE TABLE `jobs` (
	`id` text PRIMARY KEY NOT NULL,
	`owner` text NOT NULL,
	`tool` text NOT NULL,
	`arguments` text NOT NULL,
	`state` text DEFAULT 'queued' NOT NULL,
	`result` text,
	`expires` integer NOT NULL
);
--> statement-breakpoint
CREATE UNIQUE INDEX `jobs_owner` ON `jobs` (`owner`);--> statement-breakpoint
CREATE INDEX `jobs_expires` ON `jobs` (`expires`);