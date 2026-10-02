"""Local MCP tools backed by the existing EventKit helper. No network listener."""
import json
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

ROOT = Path(__file__).resolve().parent
mcp = FastMCP("Mac Calendar Helper")
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
CREATE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=True, idempotentHint=False)
EDIT = ToolAnnotations(readOnlyHint=False, destructiveHint=True, openWorldHint=True, idempotentHint=False)


def run_helper(*arguments: str) -> Any:
    binary = ROOT / "CalendarHelper.app/Contents/MacOS/CalendarHelper"
    if not binary.is_file():
        raise RuntimeError("Helper is not built. Run setup-plugin.sh on this Mac first.")
    result = subprocess.run([str(binary), *arguments], capture_output=True, text=True, timeout=200, check=False)
    try:
        data = json.loads(result.stdout)
    except json.JSONDecodeError:
        raise RuntimeError("Calendar helper returned no valid JSON. Check local Calendar permission and build.") from None
    if result.returncode or (isinstance(data, dict) and "error" in data):
        raise RuntimeError(data.get("error", "Calendar helper failed.") if isinstance(data, dict) else "Calendar helper failed.")
    return data


def check_timestamp(value: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError("Use an ISO 8601 timestamp with an explicit timezone.") from None
    if parsed.tzinfo is None:
        raise ValueError("An explicit timezone offset is required.")
    return parsed


def check_range(start: str, end: str) -> None:
    if check_timestamp(end) <= check_timestamp(start):
        raise ValueError("End must be after start.")


@mcp.tool(annotations=READ)
def calendar_access_status() -> dict[str, Any]:
    """Check existing Calendar permission without requesting it or reading events."""
    return run_helper("status")


@mcp.tool(annotations=READ)
def list_calendars() -> dict[str, Any]:
    """List calendar IDs, titles, sources and writability on this Mac. May request macOS permission."""
    return {"calendars": run_helper("calendars")}


@mcp.tool(annotations=READ)
def list_events(start: str, end: str, calendar_id: str | None = None) -> dict[str, Any]:
    """List events overlapping [start, end), up to 366 days. Use ISO 8601 timestamps with timezone offsets. Optionally restrict to a calendar ID from list_calendars. Returns occurrence start, event ID, title, end, calendar ID, all-day and recurrence flags."""
    check_range(start, end)
    if (check_timestamp(end) - check_timestamp(start)).total_seconds() > 366 * 86400:
        raise ValueError("Choose a date range of at most 366 days.")
    arguments = ["events", start, end]
    if calendar_id is not None:
        arguments.append(calendar_id)
    return run_helper(*arguments)


@mcp.tool(annotations=CREATE)
def create_event(calendar_id: str, title: str, start: str, end: str) -> dict[str, Any]:
    """Create a timed event in an explicitly selected writable calendar. Start/end require timezone offsets. Only call for a user-requested creation. Search for an existing event before retries: creation is not idempotent. No invites or recurring-series creation."""
    check_range(start, end)
    if not title.strip():
        raise ValueError("A nonblank title is required.")
    return run_helper("create", calendar_id, title, start, end)


@mcp.tool(annotations=EDIT)
def reschedule_event(event_id: str, original_start: str, start: str, end: str, title: str | None = None) -> dict[str, Any]:
    """Move one timed occurrence without attendees; optionally rename it. Use event_id and original_start returned by a fresh list_events query to identify the occurrence. All timestamps require timezone offsets. Only call for the user's requested edit; never update an entire series. Requery afterward. All-day events and meetings with attendees are unsupported."""
    check_timestamp(original_start)
    check_range(start, end)
    arguments = ["update", event_id, original_start, start, end]
    if title is not None:
        if not title.strip():
            raise ValueError("A nonblank title is required.")
        arguments.append(title)
    return run_helper(*arguments)


if __name__ == "__main__":
    mcp.run(transport="stdio")
