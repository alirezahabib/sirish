import json
import subprocess
import unittest
from unittest.mock import patch

import server


class CalendarToolsTests(unittest.TestCase):
    def test_update_preserves_occurrence_and_treats_title_as_data(self):
        title = "Focus $(touch /tmp/never) `whoami`"
        with patch("server.run_helper", return_value={"id": "event"}) as run:
            server.reschedule_event("event", "2026-10-02T09:00:00-07:00", "2026-10-02T11:00:00-07:00", "2026-10-02T12:00:00-07:00", title)
        run.assert_called_once_with("update", "event", "2026-10-02T09:00:00-07:00", "2026-10-02T11:00:00-07:00", "2026-10-02T12:00:00-07:00", title)

    def test_invalid_range_never_calls_helper(self):
        with patch("server.run_helper") as run:
            for start, end in [("2026-10-02T09:00:00", "2026-10-02T10:00:00"), ("2026-10-02T11:00:00Z", "2026-10-02T10:00:00Z"), ("2026-01-01T00:00:00Z", "2028-01-01T00:00:00Z")]:
                with self.assertRaises(ValueError):
                    server.list_events(start, end)
        run.assert_not_called()

    def test_helper_error_is_not_reported_as_success(self):
        result = subprocess.CompletedProcess([], 1, json.dumps({"error": "Calendar access was not granted."}), "")
        with patch("pathlib.Path.is_file", return_value=True), patch("server.subprocess.run", return_value=result):
            with self.assertRaisesRegex(RuntimeError, "not granted"):
                server.calendar_access_status()

    def test_create_rejects_blank_title_before_write(self):
        with patch("server.run_helper") as run:
            with self.assertRaises(ValueError):
                server.create_event("calendar", " ", "2026-10-02T09:00:00Z", "2026-10-02T10:00:00Z")
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
