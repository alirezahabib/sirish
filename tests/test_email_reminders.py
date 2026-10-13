import unittest
from unittest.mock import patch
import server

class EmailReminderTests(unittest.TestCase):
    args = dict(account_id='account', message_id=12, list_id='list', title='Reply', due='2026-10-21T10:00:00-07:00', mailbox_path=['INBOX'])
    source = {'headers': 'Message-ID: <unique@example.invalid>\nSubject: Request\nFrom: Person <person@example.invalid>\n'}
    link = 'message://%3Cunique%40example.invalid%3E'

    def reminder(self):
        return dict(id='reminder', title='Reply', due='2026-10-21T17:00:00Z', url=self.link, completed=False)

    def test_create_includes_link_in_url_and_notes(self):
        with patch('server.run_native', return_value=self.source), patch('server.list_reminders', side_effect=[{'reminders': []}, {'reminders': [self.reminder()]}]), patch('server.create_reminder', return_value=self.reminder()) as create:
            result = server.create_reminder_from_email(**self.args, notes='My note', time_zone='America/Los_Angeles')
        self.assertTrue(result['created'])
        self.assertEqual(create.call_args.kwargs['url'], self.link)
        self.assertEqual(create.call_args.kwargs['notes'], 'My note\n\nSource email: Request\nFrom: Person <person@example.invalid>\nShow in Mail: '+self.link)
        self.assertEqual(create.call_args.kwargs['time_zone'], 'America/Los_Angeles')

    def test_completed_repeat_is_not_recreated_or_reopened(self):
        completed = dict(self.reminder(), completed=True)
        with patch('server.run_native', return_value=self.source), patch('server.list_reminders', return_value={'reminders': [completed]}), patch('server.create_reminder') as create:
            result = server.create_reminder_from_email(**self.args)
        self.assertFalse(result['created']); self.assertTrue(result['reminder']['completed']); create.assert_not_called()

    def test_unverified_save_is_not_retried(self):
        with patch('server.run_native', return_value=self.source), patch('server.list_reminders', side_effect=[{'reminders': []}, {'reminders': [dict(self.reminder(), url='')]}]), patch('server.create_reminder', return_value=self.reminder()) as create:
            with self.assertRaisesRegex(RuntimeError, 'Query reminders before retrying'):
                server.create_reminder_from_email(**self.args)
        create.assert_called_once()

    def test_missing_message_id_never_creates_reminder(self):
        with patch('server.run_native', return_value={'headers': 'Subject: Test\n'}), patch('server.create_reminder') as create:
            with self.assertRaises(ValueError): server.create_reminder_from_email(**self.args)
        create.assert_not_called()

    def test_native_url_argument_preserves_default_timezone(self):
        with patch('server.run_helper', return_value={}) as helper:
            server.create_reminder('list', 'Reply', self.args['due'], url=self.link)
        self.assertEqual(helper.call_args.args, ('create-reminder', 'list', 'Reply', self.args['due'], '', '', self.link))

    def test_invalid_due_and_timezone_are_rejected_before_reading_mail(self):
        with patch('server.run_native') as mail:
            for changes in [dict(due='2026-10-21T10:00:00'), dict(time_zone='not/a/zone'), dict(title='')]:
                with self.assertRaises(ValueError): server.create_reminder_from_email(**dict(self.args, **changes))
        mail.assert_not_called()
