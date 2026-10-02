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
            await session.initialize()
            listed = await session.list_tools()
            assert len(listed.tools) == 5
            for tool in listed.tools:
                assert tool.annotations is not None
                for field in ("readOnlyHint", "destructiveHint", "openWorldHint"):
                    assert isinstance(getattr(tool.annotations, field), bool)
            status = await session.call_tool("calendar_access_status", {})
            assert not status.isError and status.structuredContent["fullAccess"]
            calendars = await session.call_tool("list_calendars", {})
            assert not calendars.isError
            events = await session.call_tool("list_events", {"start": "2026-10-01T00:00:00-07:00", "end": "2026-10-08T00:00:00-07:00"})
            assert not events.isError
            invalid = await session.call_tool("list_events", {"start": "2026-10-02T09:00:00", "end": "2026-10-02T10:00:00"})
            assert invalid.isError
            unknown = await session.call_tool("delete_event", {"event_id": "fixture"})
            assert unknown.isError
            print(json.dumps({"tools": len(listed.tools), "calendars": len(calendars.structuredContent["calendars"]), "events": events.structuredContent["count"], "invalid_input_rejected": True, "unsupported_deletion_rejected": True}))


asyncio.run(main())
