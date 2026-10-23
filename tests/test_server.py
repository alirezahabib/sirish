import json
import subprocess
import unittest
from unittest.mock import patch

import server


class CalendarToolsTests(unittest.TestCase):
    def test_color_validation_and_readback(self):
        saved = {"color": "#AABBCC", "colorEditable": True}
        with patch('server.run_helper', return_value=saved) as run:
            self.assertEqual(server.set_calendar_color('calendar', '#aAbBcC'), saved)
            run.assert_called_once_with('set-calendar-color', 'calendar', '#AABBCC')
            run.reset_mock()
            for value in ['red', '#abc', '#12345678', '#GGGGGG', '#123456\n', 123456, None]:
                with self.assertRaises(ValueError):
                    server.set_calendar_color('calendar', value)
            with self.assertRaises(ValueError):
                server.set_calendar_color(' ', '#123456')
            run.assert_not_called()

    def test_date_only_reminder_and_cleanup_flags(self):
        with patch('server.run_helper', return_value={}) as run:
            server.create_reminder('list', 'HW 3', '2026-10-21')
            run.assert_called_with('create-reminder', 'list', 'HW 3', '2026-10-21', '')
            server.set_reminder_due_date('list', 'id', '2026-10-21', clear_notes=True, clear_url=True)
            run.assert_called_with('date-only-reminder', 'list', 'id', '2026-10-21', 'true', 'true')
            run.reset_mock()
            with self.assertRaises(ValueError): server.set_reminder_due_date('list', 'id', '2026-02-30')
            with self.assertRaises(ValueError): server.create_reminder('list', 'HW', '2026-10-21', time_zone='UTC')
            run.assert_not_called()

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
