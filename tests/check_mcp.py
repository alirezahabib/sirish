"""Live, read-only MCP smoke check. Prints counts, never event contents."""
import asyncio
import json
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]


async def main():
    async with stdio_client(StdioServerParameters(command="/bin/zsh", args=[str(ROOT / "start-mcp.sh")])) as (read, write):
        async with ClientSession(read, write) as session:
            initialized = await session.initialize()
            assert initialized.serverInfo.name == "Sirish"
            listed = await session.list_tools()
            assert len(listed.tools) == 78
            assert "set_calendar_color" in {tool.name for tool in listed.tools}
            for tool in listed.tools:
                assert tool.annotations is not None
                for field in ("readOnlyHint", "destructiveHint", "openWorldHint"):
                    assert isinstance(getattr(tool.annotations, field), bool)
            status = await session.call_tool("calendar_access_status", {})
            assert not status.isError and status.structuredContent["fullAccess"]
            calendars = await session.call_tool("list_calendars", {})
            assert not calendars.isError
            reminders = await session.call_tool("reminders_access_status", {})
            assert not reminders.isError and reminders.structuredContent["fullAccess"]
            lists = await session.call_tool("list_reminder_lists", {})
            assert not lists.isError
            notes = await session.call_tool("list_notes_accounts", {})
            assert not notes.isError and notes.structuredContent["accounts"]
            mail = await session.call_tool("list_mail_accounts", {})
            assert not mail.isError and mail.structuredContent["accounts"]
            contacts = await session.call_tool("list_contacts", {"limit":1})
            assert not contacts.isError and contacts.structuredContent["contacts"]
            music = await session.call_tool("music_state", {})
            assert not music.isError
            playlists = await session.call_tool("list_music_playlists", {})
            assert not playlists.isError
            events = await session.call_tool("list_events", {"start": "2026-10-01T00:00:00-07:00", "end": "2026-10-08T00:00:00-07:00"})
            assert not events.isError
            invalid = await session.call_tool("list_events", {"start": "2026-10-02T09:00:00", "end": "2026-10-02T10:00:00"})
            assert invalid.isError
            unknown = await session.call_tool("delete_event", {"event_id": "fixture"})
            assert unknown.isError
            print(json.dumps({"tools": len(listed.tools), "calendars": len(calendars.structuredContent["calendars"]), "reminder_lists": len(lists.structuredContent["lists"]), "notes_accounts": len(notes.structuredContent["accounts"]), "mail_accounts": len(mail.structuredContent["accounts"]), "contacts":contacts.structuredContent["total"], "music_playlists":len(playlists.structuredContent["playlists"]), "events": events.structuredContent["count"], "invalid_input_rejected": True, "unsupported_deletion_rejected": True}))


asyncio.run(main())
