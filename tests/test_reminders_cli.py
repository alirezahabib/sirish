"""Read-only/invalid-write checks against the built local helper; no reminders are created."""
import json
from pathlib import Path
import subprocess
import unittest

HELPER = Path(__file__).resolve().parents[1] / "calendar-helper"
BINARY = HELPER.parent / "CalendarHelper.app/Contents/MacOS/CalendarHelper"


class ReminderValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not BINARY.exists():
            raise unittest.SkipTest("Build the native helper before running CLI checks.")

    def rejected(self, *args):
        result = subprocess.run([str(HELPER), *args], capture_output=True, text=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        return json.loads(result.stdout)["error"]

    def test_ambiguous_due_time_cannot_create_reminder(self):
        for due in ["2026-10-13", "2026-10-13T10:00:00", "2026-13-01T10:00:00-07:00"]:
            with self.subTest(due=due):
                self.assertIn("ISO 8601", self.rejected("create-reminder", "not-a-list", "HW 2", due))

    def test_blank_title_cannot_create_reminder(self):
        self.assertIn("nonblank", self.rejected("create-reminder", "not-a-list", " ", "2026-10-13T10:00:00-07:00"))

    def test_invalid_time_zone_cannot_create_reminder(self):
        self.assertIn("time zone", self.rejected("create-reminder", "not-a-list", "HW 2", "2026-10-13T10:00:00-07:00", "", "Not/AZone"))


if __name__ == "__main__":
    unittest.main()
