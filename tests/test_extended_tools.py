import json
import subprocess
import tempfile
from email.message import EmailMessage
import unittest
from pathlib import Path
from unittest.mock import patch

from pydantic import ValidationError

import native_tools as tools
import server


class ExtendedToolsTests(unittest.TestCase):
    def test_calendar_message_url_without_alerts(self):
        with patch('server.run_helper', return_value={}) as helper:
            server.create_event('calendar', 'Inspection', '2026-10-21T10:00:00-07:00', '2026-10-21T16:00:00-07:00', url='message://%3Ctest%40example.invalid%3E')
            self.assertEqual(helper.call_args.args[-4:], ('', '', '', 'message://%3Ctest%40example.invalid%3E'))
            helper.reset_mock()
            with self.assertRaises(ValueError):
                server.create_event('calendar', 'Inspection', '2026-10-21T10:00:00-07:00', '2026-10-21T16:00:00-07:00', url='javascript:alert(1)')
            helper.assert_not_called()

    def test_calendar_alerts_are_validated_and_forwarded(self):
        with patch('server.run_helper', return_value={}) as helper:
            server.create_event('calendar', 'Exam', '2026-12-09T16:30:00-08:00', '2026-12-09T18:30:00-08:00', alerts_minutes_before=[1440,10080,1440])
            self.assertEqual(helper.call_args.args[-3:], ('', '', '10080,1440'))
            helper.reset_mock()
            for alerts in ([], [-1], [True], [1.5], [525601]):
                with self.assertRaises(ValueError):
                    server.create_event('calendar', 'Exam', '2026-12-09T16:30:00-08:00', '2026-12-09T18:30:00-08:00', alerts_minutes_before=alerts)
            helper.assert_not_called()

    def test_reply_quote_must_include_the_entire_original(self):
        original='Hi Alireza,\nPlease send your public key.\nEarlier conversation'
        reply='My reply\n\nOn Monday, sender wrote:\n> Hi Alireza,\n> Please send your public key.\n> Earlier conversation\n'
        self.assertTrue(tools.reply_contains_original(original,reply))
        self.assertFalse(tools.reply_contains_original(original,reply.replace('> Earlier conversation\n','')))
        combined=tools.reply_body_with_history('My reply',{'content':original,'sender':'sender@example.invalid','received':'2026-10-12T12:00:00Z'})
        self.assertTrue(combined.startswith('My reply\n\n'))
        self.assertTrue(tools.reply_contains_original(original,combined))

    def test_threaded_body_edit_is_refused_before_mutation(self):
        draft={'id':7,'subject':'Re: subject','sender':'one@example.invalid','content':'Reviewed body','to':[],'cc':[],'bcc':[]}
        with patch('native_tools._invoke',return_value={'drafts':[draft]}) as invoke,patch('native_tools.attachment_paths',return_value=[]),patch('native_tools.verify_saved_draft',return_value={'in_reply_to':'<original@example.invalid>'}):
            with self.assertRaisesRegex(ValueError,'this draft was not changed'):
                tools.edit_mail_draft('account',tools.draft_key(draft),tools.DraftFields(body='replacement'))
        invoke.assert_called_once_with('mail','drafts',account_id='account')

    def test_saved_mime_verifies_attachment_bytes_and_reply_headers(self):
        with tempfile.TemporaryDirectory() as directory:
            file=Path(directory)/'public.pub';file.write_bytes(b'public fixture\n')
            mime=EmailMessage();mime['To']='one@example.invalid';mime['In-Reply-To']='<original@example.invalid>';mime['References']='<original@example.invalid>'
            mime.set_content('Reviewed body')
            mime.add_attachment(file.read_bytes(),maintype='application',subtype='octet-stream',filename=file.name)
            draft={'content':'Reviewed body','to':[{'address':'one@example.invalid'}],'cc':[],'bcc':[]}
            sources=[{'id':7,'source':mime.as_string()}]
            verified=tools.inspect_draft_sources(sources,draft,[str(file)])
            self.assertTrue(verified['verified']);self.assertEqual(verified['in_reply_to'],'<original@example.invalid>')
            self.assertEqual(verified['attachments'][0]['bytes'],file.stat().st_size)
            file.write_bytes(b'different')
            with self.assertRaisesRegex(RuntimeError,'contents do not match'):tools.inspect_draft_sources(sources,draft,[str(file)])

    def test_multiple_attachments_require_every_file_exactly_once(self):
        with tempfile.TemporaryDirectory() as directory:
            files = [Path(directory) / name for name in ('one.pdf', 'two.pdf')]
            for i, file in enumerate(files):
                file.write_bytes(b'%PDF fixture ' + bytes([i]))
            mime = EmailMessage(); mime['To'] = 'one@example.invalid'
            mime.set_content('Reviewed body')
            draft = {'content': 'Reviewed body', 'to': [{'address': 'one@example.invalid'}], 'cc': [], 'bcc': []}
            paths = list(map(str, files))
            for file in files:
                mime.add_attachment(file.read_bytes(), maintype='application', subtype='pdf', filename=file.name)
            def verify(message):
                return tools.inspect_draft_sources([{'id': 7, 'source': message.as_string()}], draft, paths)
            self.assertEqual(len(verify(mime)['attachments']), 2)
            removed = mime.get_payload().pop()
            with self.assertRaisesRegex(RuntimeError, 'contents do not match'):
                verify(mime)
            mime.attach(removed); mime.attach(removed)
            with self.assertRaisesRegex(RuntimeError, 'contents do not match'):
                verify(mime)

    def test_new_draft_batches_attachment_paths_in_one_native_call(self):
        files = ['/tmp/one.pdf', '/tmp/two "literal" $(name).pdf']
        responses = [subprocess.CompletedProcess([], 0, '{"id":29}', ''),
                     subprocess.CompletedProcess([], 0, '29', '')]
        with patch('native_tools.subprocess.run', side_effect=responses) as run:
            self.assertEqual(tools._invoke('mail', 'create-draft', attachments=files), {'id':29})
        create, attach = run.call_args_list
        self.assertEqual(json.loads(create.kwargs['input'])['attachments'], [])
        self.assertEqual(attach.args[0][-4:], ['--attach', '29', *files])
        self.assertNotIn('shell', attach.kwargs)

    def test_attachment_cache_cannot_stand_in_for_saved_attachment(self):
        with tempfile.TemporaryDirectory() as directory:
            file=Path(directory)/'public.pub';file.write_bytes(b'public fixture')
            mime=EmailMessage();mime['To']='one@example.invalid';mime.set_content('Reviewed body')
            draft={'content':'Reviewed body','to':[{'address':'one@example.invalid'}],'cc':[],'bcc':[]}
            sources=[{'id':7,'source':mime.as_string()}]
            with self.assertRaisesRegex(RuntimeError,'contents do not match'):tools.inspect_draft_sources(sources,draft,[str(file)])
            with self.assertRaisesRegex(RuntimeError,'ambiguous'):tools.inspect_draft_sources(sources+sources,draft,[])

    def test_compose_body_and_paths_are_data_not_source(self):
        body='literal $(whoami) `uname` "quotes"\n'*3000
        response=subprocess.CompletedProcess([],0,'7','')
        def native_call(args,**kwargs):
            self.assertEqual(Path(args[6]).read_text(),body)
            self.assertEqual(Path(args[6]).stat().st_mode & 0o777,0o600)
            return response
        with patch('native_tools.subprocess.run',side_effect=native_call) as run:
            self.assertEqual(tools.prepare_native_reply({'account_id':'account','message_id':9,'body':body,'reply_all':True,'attachments':['/tmp/public.pub']},['INBOX']),7)
        self.assertNotIn(body,run.call_args.args[0]);self.assertNotIn('shell',run.call_args.kwargs)
        self.assertFalse(Path(run.call_args.args[0][6]).exists())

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
        self.assertEqual(len(registered),75)
        for name in ['send_mail','send_mail_draft','create_contact','play_music']:
            self.assertFalse(registered[name].annotations.readOnlyHint)
            self.assertFalse(registered[name].annotations.idempotentHint)
        for name in ['delete_note','delete_contact','delete_mail_message','edit_note']:
            self.assertTrue(registered[name].annotations.destructiveHint)
        for name in ['music_state','search_contacts','read_contact','search_notes']:
            self.assertTrue(registered[name].annotations.readOnlyHint)


if __name__ == '__main__':unittest.main()
