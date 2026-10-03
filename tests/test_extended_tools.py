import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

import native_tools as tools
import server


class ExtendedToolsTests(unittest.TestCase):
    def test_body_and_attachment_names_are_stdin_data(self):
        value = 'quotes " and $(touch /tmp/never) `whoami`\n' * 3000
        response = subprocess.CompletedProcess([],0,'{}','')
        with patch('native_tools.subprocess.run',return_value=response) as run:
            tools.create_note('account','folder','Literal',value)
        call=run.call_args
        self.assertEqual(json.loads(call.kwargs['input'])['body'],value)
        self.assertEqual(call.args[0][-1],'--json-stdin')
        self.assertNotIn(value,call.args[0])
        self.assertNotIn('shell',call.kwargs)

    def test_mail_headers_and_recipients_reject_injection_before_access(self):
        with patch('native_tools.run') as run:
            for address in ['x@example.com\nBcc: other@example.com','Name <x@example.com>','invalid']:
                with self.assertRaises(ValidationError):
                    tools.send_mail('account','subject','body',[address])
            with self.assertRaises(ValidationError):
                tools.send_mail('account','subject\r\nBcc: x@example.com','body',['x@example.com'])
            with self.assertRaises(ValueError):
                tools.send_mail('account','subject','body',[])
        run.assert_not_called()

    def test_draft_patch_preserves_omitted_fields_and_empty_list_clears(self):
        with patch('native_tools.run',return_value={}) as run:
            tools.edit_mail_draft('account','compose:'+'a'*64,tools.DraftFields(to=[],body=''))
        self.assertEqual(run.call_args.kwargs,{'account_id':'account','draft_id':'compose:'+'a'*64,'to':[],'body':'','replace_attachments':False,'expected_revision':None})

    def test_contact_patch_omission_and_clear_have_distinct_meanings(self):
        with patch('native_tools.run',return_value={}) as run:
            tools.edit_contact('id',tools.ContactFields(phones=[],birth_date=None))
        self.assertEqual(run.call_args.kwargs['fields'],{'phones':[],'birth_date':None})
        for fields in [{'emails':None},{'birth_date':'2026-02-30'},{'password':'secret'}]:
            with self.assertRaises(ValidationError): tools.ContactFields(**fields)
        self.assertEqual(tools.ContactAddress(country='US',country_code='us').country_code,'US')
        self.assertEqual(tools.ContactAddress().country,'')

    def test_nonexistent_attachment_and_existing_output_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'existing.txt';path.write_text('keep')
            with patch('native_tools.run') as run:
                with self.assertRaises(ValidationError): tools.DraftFields(attachments=[str(Path(directory)/'missing')])
                with self.assertRaises(ValueError): tools.save_mail_attachment('a',1,'id',str(path),mailbox='INBOX')
            run.assert_not_called();self.assertEqual(path.read_text(),'keep')

    def test_settings_pagination_and_target_validation_precede_access(self):
        with patch('native_tools.run') as run:
            for value in [-1,101,True]:
                with self.assertRaises(ValueError):tools.set_music_settings(volume=value)
            for value in [-1,float('inf'),float('nan')]:
                with self.assertRaises(ValueError):tools.set_music_settings(position=value)
            with self.assertRaises(ValueError):tools.control_music('execute-shell')
            with self.assertRaises(ValueError):tools.move_mail_message('a',1,[],mailbox='INBOX')
            with self.assertRaises(ValueError):tools.read_mail_draft('a',True)
            with self.assertRaises(ValueError):tools.list_contacts(offset=-1)
            with self.assertRaises(ValueError):tools.edit_note('a','n')
        run.assert_not_called()

    def test_native_error_and_invalid_response_are_not_success(self):
        for response in [subprocess.CompletedProcess([],1,'','Operation denied'),subprocess.CompletedProcess([],0,'garbage','')]:
            with patch('native_tools.subprocess.run',return_value=response):
                with self.assertRaises(RuntimeError):tools.music_state()

    def test_identity_survives_body_normalization_but_revision_changes(self):
        draft={"id":0,"subject":"Subject","sender":"sender@example.invalid","content":"before","to":[],"cc":[],"bcc":[]}
        updated=dict(draft,content="after")
        self.assertEqual(tools.draft_key(draft),tools.draft_key(updated))
        self.assertNotEqual(tools.draft_revision(draft),tools.draft_revision(updated))

    def test_stale_review_never_reaches_send(self):
        draft={"id":0,"subject":"Subject","sender":"sender@example.invalid","content":"changed","to":[],"cc":[],"bcc":[]}
        key=tools.draft_key(draft)
        with patch('native_tools._invoke',return_value={"drafts":[draft]}) as invoke:
            with self.assertRaisesRegex(ValueError,'changed since review'):
                tools.send_mail_draft('account',key,expected_revision='stale')
        self.assertEqual(invoke.call_count,1)
        self.assertEqual(invoke.call_args.args,('mail','drafts'))

    def test_attachment_cache_is_private_local_metadata(self):
        with tempfile.TemporaryDirectory() as directory,patch('native_tools.ROOT',Path(directory)):
            paths=['/tmp/a literal $(whoami).txt']
            tools.attachment_paths('opaque',paths)
            self.assertEqual(tools.attachment_paths('opaque'),paths)
            file=Path(directory)/'.runtime/draft-attachments.json'
            self.assertEqual(file.stat().st_mode & 0o777,0o600)
            tools.attachment_paths('opaque',remove=True)
            self.assertIsNone(tools.attachment_paths('opaque'))

    def test_mcp_discovery_has_explicit_send_and_delete_annotations(self):
        registered=server.mcp._tool_manager._tools
        self.assertEqual(len(registered),74)
        for name in ['send_mail','send_mail_draft','create_contact','play_music']:
            self.assertFalse(registered[name].annotations.readOnlyHint)
            self.assertFalse(registered[name].annotations.idempotentHint)
        for name in ['delete_note','delete_contact','delete_mail_message','edit_note']:
            self.assertTrue(registered[name].annotations.destructiveHint)
        for name in ['music_state','search_contacts','read_contact','search_notes']:
            self.assertTrue(registered[name].annotations.readOnlyHint)


if __name__ == '__main__':unittest.main()
