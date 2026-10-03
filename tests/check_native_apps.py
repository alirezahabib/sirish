"""Opt-in native fixture check. No email is sent and no music is played.

Requires an authorized Mac. Uses only temporary records and prints app/check
names, not account IDs, message bodies or existing personal app data.
"""
import json
import sys
import tempfile
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import native_tools as tools


def passed(app):
    print(json.dumps({"app":app,"fixture_checks_passed":True}),flush=True)


def main():
    name="Open Siri verification "+str(uuid.uuid4())[:12]
    cleanup=[]
    mail_account=None
    try:
        account=tools.run("notes","accounts")["accounts"][0]["id"]
        folder=tools.create_notes_folder(account,name)
        cleanup.append((tools.delete_notes_folder,(account,folder["id"])))
        destination=tools.create_notes_folder(account,name+" moved")
        cleanup.append((tools.delete_notes_folder,(account,destination["id"])))
        note=tools.create_note(account,folder["id"],name,"literal <tag> & $(whoami)")
        cleanup.append((tools.delete_note,(account,note["id"])))
        assert "literal <tag>" in tools.run("notes","read",account_id=account,note_id=note["id"],format="plain")["content"]
        tools.edit_note(account,note["id"],title=name+" edited",body="updated")
        tools.append_note(account,note["id"],"appended <text>")
        assert "appended <text>" in tools.run("notes","read",account_id=account,note_id=note["id"],format="plain")["content"]
        assert len(tools.search_notes(account,name)["notes"])==1
        try:
            tools.edit_note(account,note["id"],body="stale",expected_modified="2000-01-01T00:00:00.000Z")
            raise AssertionError("Stale note write allowed")
        except RuntimeError as error:
            assert "changed since" in str(error)
        tools.move_note(account,note["id"],destination["id"])
        tools.rename_notes_folder(account,destination["id"],name+" renamed")
        passed("notes")

        person=tools.create_contact(tools.ContactFields(first_name=name,last_name="Fixture",emails=[tools.ContactValue(label="work",value="fixture@example.invalid")],urls=[tools.ContactValue(value="https://example.invalid")],addresses=[tools.ContactAddress(city="Test City",country_code="US")]))
        cleanup.append((tools.delete_contact,(person["id"],)))
        updated=tools.edit_contact(person["id"],tools.ContactFields(job_title="Fixture role",phones=[],birth_date="1990-01-02"))
        assert updated["job_title"]=="Fixture role" and not updated["phones"]
        updated=tools.edit_contact(person["id"],tools.ContactFields(birth_date=None))
        assert updated["birth_date"] is None
        assert tools.search_contacts(name)["total"]==1
        assert "BEGIN:VCARD" in tools.read_contact_vcard(person["id"])["vcard"]
        group=tools.create_contact_group(name)
        cleanup.append((tools.delete_contact_group,(group["id"],)))
        tools.set_contact_group(person["id"],group["id"])
        assert tools.list_contacts(group_id=group["id"])["total"]==1
        tools.set_contact_group(person["id"],group["id"],False)
        tools.rename_contact_group(group["id"],name+" renamed")
        passed("contacts")

        playlist=tools.create_music_playlist(name)
        cleanup.append((tools.delete_music_playlist,(playlist["id"],)))
        tools.rename_music_playlist(playlist["id"],name+" renamed")
        assert tools.list_music_tracks(playlist["id"])["total"]==0
        tracks=tools.list_music_tracks(limit=1)["tracks"]
        if tracks:
            track_id=tracks[0]["id"]
            tools.set_music_playlist_track(playlist["id"],track_id)
            assert tools.list_music_tracks(playlist["id"])["total"]==1
            tools.set_music_playlist_track(playlist["id"],track_id,False)
            assert tools.list_music_tracks(playlist["id"])["total"]==0
            assert tools.read_music_track(track_id)["id"]==track_id
        passed("music")

        account=tools.run("mail","accounts")["accounts"][0]["id"]
        mail_account=account
        with tempfile.TemporaryDirectory(prefix="open-siri-fixture-") as directory:
            attachment=Path(directory)/"fixture.txt"
            attachment.write_text("Open Siri fixture",encoding="utf-8")
            draft=tools.create_mail_draft(account,name,"initial body",["fixture@example.invalid"],attachments=[str(attachment)])
            try:
                draft=tools.edit_mail_draft(account,draft["id"],tools.DraftFields(body="updated body",cc=["cc@example.invalid"]))
                current=tools.read_mail_draft(account,draft["id"])
                assert "updated body" in current["content"] and len(current["cc"])==1
                assert tools.attachment_paths(draft["id"])==[str(attachment.resolve())]
                passed("mail")
            finally:
                for current in tools.list_mail_drafts(account)["drafts"]:
                    if current["subject"]==name:
                        tools.delete_mail_draft(account,current["id"])
    finally:
        failures=[]
        # Saved compose copies are independent native messages on some releases.
        if mail_account is not None:
            try:
                for box in tools.run("mail","mailboxes",account_id=mail_account)["mailboxes"]:
                    if box["name"].lower()=="drafts":
                        for message in tools.search_mail_messages(mail_account,name,mailbox_path=box["path"])["messages"]:
                            if message["subject"]==name:
                                tools.delete_mail_message(mail_account,message["id"],mailbox_path=box["path"])
            except Exception as error:
                failures.append({"operation":"saved_draft_cleanup","error":str(error)})
        for function,args in reversed(cleanup):
            try:function(*args)
            except Exception as error:failures.append({"operation":function.__name__,"error":str(error)})
        print(json.dumps({"cleanup_errors":failures}),flush=True)
        if failures:raise RuntimeError("Fixture cleanup incomplete; see errors above.")


if __name__=="__main__":main()
