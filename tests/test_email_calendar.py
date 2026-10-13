import unittest
from unittest.mock import patch
import server


class EmailCalendarTests(unittest.TestCase):
    args = dict(account_id='account', message_id=12, calendar_id='calendar',
                title='Inspection', start='2026-10-21T10:00:00-07:00',
                end='2026-10-21T16:00:00-07:00', mailbox_path=['Archive', 'Housing'])
    source = {'headers': 'Message-ID: <unique+id@example.invalid>\nSubject: =?utf-8?q?Inspection_notice?=\nFrom: Housing <housing@example.invalid>\n'}
    link = 'message://%3Cunique%2Bid%40example.invalid%3E'

    def event(self):
        return dict(id='event', title='Inspection', start='2026-10-21T17:00:00Z',
                    end='2026-10-21T23:00:00Z', url=self.link)

    def test_create_links_selected_email_and_verifies_saved_event(self):
        with patch('server.run_native', return_value=self.source) as mail, patch('server.list_events', side_effect=[{'events': []}, {'events': [self.event()]}]), patch('server.create_event', return_value=self.event()) as create:
            result = server.create_event_from_email(**self.args, notes='Not required to attend.', alerts_minutes_before=[1440])
        mail.assert_called_once_with('mail', 'source', account_id='account', message_id=12, mailbox_path=['Archive', 'Housing'])
        self.assertTrue(result['created'])
        self.assertEqual(create.call_args.kwargs['url'], self.link)
        self.assertEqual(create.call_args.kwargs['alerts_minutes_before'], [1440])
        self.assertEqual(create.call_args.kwargs['notes'], 'Not required to attend.\n\nSource email: Inspection notice\nFrom: Housing <housing@example.invalid>')

    def test_exact_repeat_reuses_event_with_equivalent_timezone(self):
        with patch('server.run_native', return_value=self.source), patch('server.list_events', return_value={'events': [self.event()]}), patch('server.create_event') as create:
            result = server.create_event_from_email(**self.args)
        self.assertFalse(result['created']); create.assert_not_called()

    def test_bad_message_ids_never_write(self):
        for headers in ['Subject: absent\n', 'Message-ID: bad\n', 'Message-ID: <a@b>\nMessage-ID: <c@d>\n', 'Message-ID: <white space@b>\n']:
            with self.subTest(headers=headers), patch('server.run_native', return_value={'headers': headers}), patch('server.create_event') as create:
                with self.assertRaises(ValueError): server.create_event_from_email(**self.args)
                create.assert_not_called()

    def test_unverified_save_is_not_retried(self):
        with patch('server.run_native', return_value=self.source), patch('server.list_events', side_effect=[{'events': []}, {'events': []}]), patch('server.create_event', return_value=self.event()) as create:
            with self.assertRaisesRegex(RuntimeError, 'Query events before retrying'):
                server.create_event_from_email(**self.args)
        create.assert_called_once()

    def test_different_time_is_not_suppressed(self):
        other = dict(self.event(), start='2026-10-21T18:00:00Z')
        with patch('server.run_native', return_value=self.source), patch('server.list_events', side_effect=[{'events': [other]}, {'events': [self.event()]}]), patch('server.create_event', return_value=self.event()) as create:
            self.assertTrue(server.create_event_from_email(**self.args)['created'])
        create.assert_called_once()

    def test_invalid_alerts_rejected_before_mail_access(self):
        with patch('server.run_native') as mail:
            with self.assertRaises(ValueError): server.create_event_from_email(**self.args, alerts_minutes_before=[-1])
        mail.assert_not_called()
