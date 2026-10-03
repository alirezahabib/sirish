import json
import subprocess
import unittest
from unittest.mock import patch

import server


class NativeToolsTests(unittest.TestCase):
    def test_omitted_and_empty_reminder_notes_have_different_meanings(self):
        with patch("server.run_helper", return_value={}) as run:
            server.edit_reminder("list", "item", "Title")
            run.assert_called_with("rename-reminder", "list", "item", "Title")
            server.edit_reminder("list", "item", "Title", "")
            run.assert_called_with("rename-reminder", "list", "item", "Title", "")

    def test_bad_due_date_or_time_zone_never_reaches_native_write(self):
        with patch("server.run_helper") as run:
            with self.assertRaises(ValueError):
                server.create_reminder("list", "Title", "2026-10-13T10:00:00")
            with self.assertRaises(ValueError):
                server.create_reminder("list", "Title", "2026-10-13T10:00:00-07:00", time_zone="Invalid/Zone")
        run.assert_not_called()

    def test_mail_and_notes_reads_are_bounded_before_native_access(self):
        with patch("server.run_native") as run:
            for count in [0, 51, True]:
                with self.assertRaises(ValueError):
                    server.list_mail_messages("account", "INBOX", count)
            with self.assertRaises(ValueError):
                server.read_note("account", "note", "unsupported")
            with self.assertRaises(ValueError):
                server.read_mail_message("account", -1, mailbox="INBOX")
        run.assert_not_called()

    def test_native_app_arguments_are_literal_and_never_shell_code(self):
        value = 'A "quoted" folder $(whoami) `uname`'
        with patch("native_tools.subprocess.run", return_value=subprocess.CompletedProcess([], 0, '{}', '')) as run:
            server.list_mail_messages("account", value, 1)
        call = run.call_args
        self.assertEqual(call.args[0][-3:], ["mail", "list", "--json-stdin"])
        self.assertEqual(json.loads(call.kwargs['input'])['mailbox'], value)
        self.assertNotIn("shell", call.kwargs)

    def test_denied_native_access_is_an_error_not_empty_success(self):
        with patch("native_tools.subprocess.run", return_value=subprocess.CompletedProcess([], 1, '', 'Automation permission denied')):
            with self.assertRaisesRegex(RuntimeError, "permission denied"):
                server.list_mail_accounts()


if __name__ == "__main__":
    unittest.main()
