import unittest
from unittest.mock import patch
import native_tools as n

class MailFlagTests(unittest.TestCase):
    def test_flag_only_and_combined_search(self):
        with patch('native_tools.run', return_value={}) as run:
            n.search_mail_messages('a', flagged=True, mailbox='INBOX')
            self.assertTrue(run.call_args.kwargs['flagged'])
            n.search_mail_messages('a', 'invoice', flag_index=1, offset=10, mailbox='INBOX')
            self.assertEqual(run.call_args.kwargs['flag_index'], 1)
            self.assertEqual(run.call_args.kwargs['offset'], 10)
            n.search_mail_messages('a', flag_index=-1, flagged=False, mailbox='INBOX')

    def test_invalid_filters_never_access_mail(self):
        with patch('native_tools.run') as run:
            for args in ({}, {'flag_index':True}, {'flag_index':7}, {'flag_index':1.5}, {'flagged':'true'}, {'flagged':False,'flag_index':0}, {'flagged':True,'flag_index':-1}):
                with self.assertRaises(ValueError):
                    n.search_mail_messages('a', **args)
            run.assert_not_called()
