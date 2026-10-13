"""Read-only/invalid-write checks against the built local helper; no reminders are created."""
import json
from pathlib import Path
import subprocess
import unittest

HELPER = Path(__file__).resolve().parents[1] / "sirish"
BINARY = HELPER.parent / "Sirish.app/Contents/MacOS/Sirish"


class ReminderValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not BINARY.exists():
            raise unittest.SkipTest("Build the native helper before running CLI checks.")

    def rejected(self, *args):
        result = subprocess.run([str(HELPER), "reminders", *args], capture_output=True, text=True, timeout=5)
        self.assertNotEqual(result.returncode, 0)
        return json.loads(result.stdout)["error"]

    def test_ambiguous_due_time_cannot_create_reminder(self):
        for due in ["2026-10-13T10:00:00", "2026-13-01T10:00:00-07:00"]:
            with self.subTest(due=due):
                self.assertIn("ISO 8601", self.rejected("create", "not-a-list", "HW 2", due))

    def test_date_only_deadline_is_accepted_before_list_validation(self):
        self.assertIn("Reminder list", self.rejected("create", "not-a-list", "HW 2", "2026-10-13"))

    def test_blank_title_cannot_create_reminder(self):
        self.assertIn("nonblank", self.rejected("create", "not-a-list", " ", "2026-10-13T10:00:00-07:00"))

    def test_invalid_time_zone_cannot_create_reminder(self):
        self.assertIn("time zone", self.rejected("create", "not-a-list", "HW 2", "2026-10-13T10:00:00-07:00", "", "Not/AZone"))


if __name__ == "__main__":
    unittest.main()
