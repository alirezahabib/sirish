// Direct native app data scripting. No UI automation, shell evaluation or network listener.
function required(value, name) {
    if (typeof value !== 'string' || !value.trim()) throw new Error(name + ' is required.');
    return value;
}
function page(p) {
    var limit = p.limit === undefined ? 10 : p.limit, offset = p.offset === undefined ? 0 : p.offset;
    if (!Number.isInteger(limit) || limit < 1 || limit > 50 || !Number.isInteger(offset) || offset < 0) throw new Error('Limit must be 1–50; offset must be nonnegative.');
    return {limit: limit, offset: offset};
}
function exact(items, id, label) {
    required(id, label + ' ID');
    var found = items.filter(function (x) { return String(x.id()) === id; });
    if (found.length !== 1) throw new Error(label + ' not found uniquely. Query its current ID again.');
    return found[0];
}
function html(text) {
    return String(text).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}
function bodyHTML(body, format) {
    if (format !== 'plain' && format !== 'html') throw new Error('Format must be plain or html.');
    return format === 'html' ? body : '<div>' + html(body).replace(/\r?\n/g, '</div><div>') + '</div>';
}
function dateString(date) { return date instanceof Date ? date.toISOString() : null; }
function identified(collection, id, label) {
    required(id, label + ' ID');
    var item = collection.byId(id);
    try { if (String(item.id()) !== id) throw new Error(label + ' ID mismatch.'); }
    catch (e) { if (e.errorNumber === -1728 || e.errorNumber === -1719) throw new Error(label + ' not found. Query its current ID again.'); throw e; }
    return item;
}
function accountFor(app, id) { return exact(app.accounts(), id, 'Account'); }
function noteInfo(note) {
    return {id: note.id(), title: note.name(), folder_id: note.container().id(), folder: note.container().name(),
        password_protected: note.passwordProtected(), shared: note.shared(), modified: dateString(note.modificationDate())};
}
function unlocked(note) {
    if (note.passwordProtected()) throw new Error('This helper does not unlock protected notes.');
    return note;
}
function noteFor(account, id) { return unlocked(identified(account.notes, id, 'Note')); }
function noteFolders(account) {
    var out = [], seen = {};
    function visit(container, depth) {
        if (depth > 30) throw new Error('Folder hierarchy is too deep.');
        container.folders().forEach(function (folder) {
            var id = folder.id();
            if (seen[id]) return;
            seen[id] = true; out.push(folder); visit(folder, depth + 1);
        });
    }
    visit(account, 0); return out;
}
function notesCommand(app, cmd, p) {
    if (cmd === 'accounts') return {accounts: app.accounts().map(function (a) {
        return {id: a.id(), name: a.name(), folder_count: a.folders().length, note_count: a.notes().length};
    })};
    var account = accountFor(app, p.account_id);
    function folder(id) { return identified(account.folders, id, 'Folder'); }
    if (cmd === 'folders') return {folders: noteFolders(account).map(function (f) {
        return {id: f.id(), name: f.name(), shared: f.shared(), note_count: f.notes().length};
    })};
    if (cmd === 'create-folder') {
        var parent = p.parent_id ? folder(p.parent_id) : account;
        var newFolder = app.Folder({name: required(p.name, 'Folder name')}); parent.folders.push(newFolder);
        return {id: newFolder.id(), name: newFolder.name()};
    }
    if (cmd === 'rename-folder') {
        var f = folder(p.folder_id); f.name = required(p.name, 'Folder name'); return {id: f.id(), name: f.name()};
    }
    if (cmd === 'delete-folder') {
        var f = folder(p.folder_id);
        if (f.notes().length || f.folders().length) throw new Error('Only empty folders can be deleted. Move/delete their contents explicitly first.');
        app.delete(f); return {deleted: true, id: p.folder_id};
    }
    if (cmd === 'list' || cmd === 'search') {
        var pg = page(p), collection=p.folder_id ? folder(p.folder_id).notes : account.notes, notes=collection();
        if (cmd === 'search') {
            var query = required(p.query, 'Query').toLowerCase(), titles=collection.name();
            notes = notes.filter(function (n,index) {
                return titles[index].toLowerCase().indexOf(query) >= 0 || (p.search_body && !n.passwordProtected() && n.plaintext().toLowerCase().indexOf(query) >= 0);
            });
        }
        return {total: notes.length, offset: pg.offset, notes: notes.slice(pg.offset, pg.offset + pg.limit).map(noteInfo)};
    }
    if (cmd === 'create') {
        var target = folder(p.folder_id), title = required(p.title, 'Title');
        var newNote = app.Note({body: '<h1>' + html(title) + '</h1>' + bodyHTML(p.body || '', p.format || 'plain')});
        target.notes.push(newNote); return noteInfo(newNote);
    }
    var note = noteFor(account, p.note_id);
    if (cmd === 'read') {
        var result = noteInfo(note), format = p.format || 'plain';
        if (format !== 'plain' && format !== 'html') throw new Error('Format must be plain or html.');
        result.format = format; result.content = format === 'html' ? note.body() : note.plaintext(); return result;
    }
    if (p.expected_modified && dateString(note.modificationDate()) !== p.expected_modified) throw new Error('Note changed since it was read. Read it again before editing.');
    if (cmd === 'edit') {
        if (p.body === undefined && p.title === undefined) throw new Error('Specify title or body.');
        if (p.body !== undefined) note.body = '<h1>' + html(p.title === undefined ? note.name() : required(p.title, 'Title')) + '</h1>' + bodyHTML(p.body, p.format || 'plain');
        else note.name = required(p.title, 'Title');
        return noteInfo(note);
    }
    if (cmd === 'append') { note.body = note.body() + bodyHTML(p.body, p.format || 'plain'); return noteInfo(note); }
    if (cmd === 'move') { app.move(note, {to: folder(p.folder_id)}); return noteInfo(note); }
    if (cmd === 'delete') { app.delete(note); return {deleted: true, id: p.note_id}; }
    if (cmd === 'attachments') return {attachments: note.attachments().map(function (a) {return {id: a.id(), name: a.name(), url: a.url(), content_id: a.contentIdentifier()};})};
    if (cmd === 'save-attachment') {
        var a = exact(note.attachments(), p.attachment_id, 'Attachment'); app.save(a, {in: Path(p.destination)});
        return {saved: true, path: p.destination};
    }
    throw new Error('Unsupported Notes command.');
}
function recipientInfo(items) { return items.map(function (r) { return {address: r.address(), name: r.name()}; }); }
function messageInfo(m) {
    return {id: m.id(), subject: m.subject(), sender: m.sender(), received: dateString(m.dateReceived()), read: m.readStatus(), flagged: m.flaggedStatus(), flag_index: m.flagIndex(), junk: m.junkMailStatus()};
}
function mailBoxes(container, prefix, depth) {
    if ((depth || 0) > 30) throw new Error('Mailbox hierarchy is too deep.');
    var out = [];
    container.mailboxes().forEach(function (b) {
        var path = (prefix || []).concat([b.name()]); out.push({box: b, path: path});
        out = out.concat(mailBoxes(b, path, (depth || 0) + 1));
    }); return out;
}
function boxFor(account, p) {
    var found = mailBoxes(account).filter(function (b) {
        return Array.isArray(p.mailbox_path) ? JSON.stringify(b.path) === JSON.stringify(p.mailbox_path) : b.box.name() === p.mailbox;
    });
    if (found.length !== 1) throw new Error('Select a unique mailbox name or an exact mailbox_path from mailboxes.');
    return found[0].box;
}
function messageFor(box, id) {
    if (!Number.isInteger(id) || id < 1) throw new Error('Use a positive numeric message ID from list.');
    var m = box.messages.byId(id); m.id(); return m;
}
function senderFor(account, sender) {
    var addresses = account.emailAddresses();
    if (!account.enabled()) throw new Error('Mail account is disabled.');
    sender = sender || addresses[0];
    if (!sender || addresses.indexOf(sender) < 0) throw new Error('Sender must be one of the selected account email_addresses.');
    return sender;
}
function validateRecipients(values) {
    if (!Array.isArray(values) || values.length > 100) throw new Error('Recipients must be an array of at most 100 email addresses.');
    values.forEach(function (v) { if (typeof v !== 'string' || !/^[^\s<>@,;]+@[^\s<>@,;]+\.[^\s<>@,;]+$/.test(v)) throw new Error('Use bare recipient email addresses without newlines.'); });
}
function setRecipients(app, draft, p) {
    [['to', 'toRecipients', 'ToRecipient'], ['cc', 'ccRecipients', 'CcRecipient'], ['bcc', 'bccRecipients', 'BccRecipient']].forEach(function (spec) {
        if (p[spec[0]] === undefined) return;
        validateRecipients(p[spec[0]]);
        draft[spec[1]]().forEach(function (r) {app.delete(r);});
        p[spec[0]].forEach(function (address) {draft[spec[1]].push(app[spec[2]]({address: address}));});
    });
}
function draftInfo(draft) {
    return {id: draft.id(), subject: draft.subject(), sender: draft.sender(), content: draft.content(),
        to: recipientInfo(draft.toRecipients()), cc: recipientInfo(draft.ccRecipients()), bcc: recipientInfo(draft.bccRecipients())};
}
function canonical(value) {
    if (value === null || typeof value !== 'object') return JSON.stringify(value);
    if (Array.isArray(value)) return '[' + value.map(canonical).join(',') + ']';
    return '{' + Object.keys(value).sort().map(function(k){return JSON.stringify(k)+':'+canonical(value[k]);}).join(',') + '}';
}
function draftFor(app, account, id, expected, checkBody) {
    function fingerprint(d) {var x=draftInfo(d);delete x.content;['to','cc','bcc'].forEach(function(k){x[k]=x[k].map(function(r){return r.address;});});return canonical(x);}
    function expectedFingerprint(x) {x=JSON.parse(JSON.stringify(x));delete x.content;['to','cc','bcc'].forEach(function(k){x[k]=x[k].map(function(r){return r.address;});});return canonical(x);}
    var found=app.outgoingMessages().filter(function(draft){
        return String(draft.id())===String(id) && account.emailAddresses().indexOf(draft.sender())>=0 && (!expected || (fingerprint(draft)===expectedFingerprint(expected) && (!checkBody || draft.content().replace(/\r\n?/g,'\n').trim()===expected.content.replace(/\r\n?/g,'\n').trim())));
    });
    if (found.length!==1) throw new Error('Draft changed or is ambiguous. Query current drafts again.');
    return found[0];
}
function applyDraft(app, draft, p, initial) {
    if (!initial) {
        // Some Mail releases silently ignore setters on hidden compose bodies.
        // Rebuild from the reviewed snapshot and remove the exact old compose.
        // This also returns a new ID and avoids depending on a visible editor.
        var info=draftInfo(draft), files=p.original_attachments;
        if (files===undefined) {
            var existing=draft.content.attachments() || [];
            if (existing.length) throw new Error('Original attachment paths are unavailable. Supply replacement attachments explicitly rather than risk losing files.');
            files=[];
        }
        var merged={subject:p.subject===undefined?info.subject:p.subject,body:p.body===undefined?info.content:p.body,sender:info.sender,
            to:p.to===undefined?info.to.map(function(r){return r.address;}):p.to,
            cc:p.cc===undefined?info.cc.map(function(r){return r.address;}):p.cc,
            bcc:p.bcc===undefined?info.bcc.map(function(r){return r.address;}):p.bcc,
            attachments:files.concat(p.attachments || [])};
        var replacement=createDraft(app,accountFor(app,p.account_id),merged);
        app.delete(draft); return replacement;
    }
    setRecipients(app, draft, p);
    (p.attachments || []).forEach(function (path) { draft.content.attachments.push(app.Attachment({fileName: Path(path)})); });
    app.save(draft); ObjC.import("Foundation"); $.NSThread.sleepForTimeInterval(0.5); return draftInfo(draft);
}
function createDraft(app, account, p) {
    ['to', 'cc', 'bcc'].forEach(function (k) { if (p[k] !== undefined) validateRecipients(p[k]); });
    var draft = app.make({new:'outgoingMessage',withProperties:{subject:p.subject || '',content:p.body || '',sender:senderFor(account,p.sender),visible:false}});
    return applyDraft(app, draft, p, true);
}
function sendDraft(app, draft) {
    var info = draftInfo(draft);
    if (!info.to.length && !info.cc.length && !info.bcc.length) throw new Error('At least one recipient is required to send.');
    if (!app.send(draft)) throw new Error('Mail did not accept sending draft ' + info.id + '. Check Outbox before retrying.');
    return {accepted_by_mail: true, draft_id: info.id, subject: info.subject, to: info.to, cc: info.cc, bcc: info.bcc, delivery_verified: false};
}
function mailCommand(app, cmd, p) {
    if (cmd === 'accounts') return {accounts: app.accounts().map(function (a) {return {id: a.id(), name: a.name(), enabled: a.enabled(), email_addresses: a.emailAddresses(), mailbox_count: a.mailboxes().length};})};
    var account = accountFor(app, p.account_id);
    if (cmd === 'mailboxes') return {mailboxes: mailBoxes(account).map(function (x) {return {name: x.box.name(), path: x.path, unread_count: x.box.unreadCount()};})};
    if (cmd === 'check') {app.checkForNewMail({for: account}); return {requested: true};}
    if (cmd === 'sync') {app.synchronize({with: account}); return {requested: true};}
    if (cmd === 'drafts') return {drafts: app.outgoingMessages().filter(function (d) {return account.emailAddresses().indexOf(d.sender()) >= 0;}).map(draftInfo)};
    if (cmd === 'create-draft' || cmd === 'send') {
        var info = createDraft(app, account, p);
        return cmd === 'send' ? sendDraft(app, draftFor(app, account, info.id, info)) : info;
    }
    if (cmd === 'read-draft' || cmd === 'edit-draft' || cmd === 'delete-draft' || cmd === 'send-draft') {
        var draft = draftFor(app, account, p.draft_id, p.expected_draft, p.check_body);
        if (cmd === 'read-draft') return draftInfo(draft);
        if (cmd === 'send-draft') return sendDraft(app, draft);
        if (cmd === 'delete-draft') { app.delete(draft); return {discarded: true, draft_id: p.draft_id}; }
        return applyDraft(app, draft, p);
    }
    if (cmd === 'create-mailbox') {
        var parent = p.mailbox_path ? boxFor(account, p) : account;
        var name=required(p.name,'Mailbox name'), b=app.Mailbox({name:name}); parent.mailboxes.push(b); return {requested:true,name:name};
    }
    var box = boxFor(account, p);
    if (cmd === 'rename-mailbox') {var name=required(p.name,'Mailbox name'); box.name=name; return {name:name};}
    if (cmd === 'delete-mailbox') {
        if (box.messages().length || box.mailboxes().length) throw new Error('Only empty mailboxes can be deleted. Move/delete contents explicitly first.');
        app.delete(box); return {deleted: true};
    }
    if (cmd === 'list' || cmd === 'search') {
        var pg = page(p), query = cmd === 'search' ? required(p.query, 'Query').toLowerCase() : null;
        var output = [], skipped = 0, scanned = 0, scanLimit = p.scan_limit || 500;
        // Read by index: fetching all Mail messages at once can be slow for large inboxes.
        for (var i = pg.offset; scanned < scanLimit; i++, scanned++) {
            var m = box.messages.at(i);
            try {m.id();} catch (e) {if (e.errorNumber === -1719 || e.errorNumber === -1728) break; throw e;}
            var info = messageInfo(m);
            if (query && (info.subject + ' ' + info.sender).toLowerCase().indexOf(query) < 0) {skipped++; continue;}
            output.push(info); if (output.length >= pg.limit) {scanned++; break;}
        }
        return {messages: output, offset: pg.offset, next_offset: pg.offset + scanned, scanned: scanned};
    }
    var message = messageFor(box, p.message_id);
    if (cmd === 'read') {
        var info = messageInfo(message); info.content = message.content(); info.to = recipientInfo(message.toRecipients());
        info.cc = recipientInfo(message.ccRecipients()); info.reply_to = message.replyTo(); return info;
    }
    if (cmd === 'source') return {id: message.id(), source: message.source(), headers: message.allHeaders()};
    if (cmd === 'edit') {
        if (p.read !== undefined) message.readStatus = p.read;
        if (p.flagged !== undefined) message.flaggedStatus = p.flagged;
        if (p.flag_index !== undefined) message.flagIndex = p.flag_index;
        if (p.junk !== undefined) message.junkMailStatus = p.junk;
        return messageInfo(message);
    }
    if (cmd === 'move' || cmd === 'copy') {
        var destination = boxFor(account, {mailbox_path: p.destination_path});
        if (cmd === 'move') message.mailbox = destination; else app.duplicate(message, {to: destination});
        return {id: p.message_id, action: cmd, destination_path: p.destination_path};
    }
    if (cmd === 'delete') {app.delete(message); return {deleted: true, id: p.message_id};}
    if (cmd === 'reply' || cmd === 'forward') {
        // Explicit composition works for saved drafts too and avoids native
        // reply commands that can hang waiting for a Mail editor/modal dialog.
        var subject=message.subject(), quote=message.content(), sender=senderFor(account,p.sender);
        var fields={subject:(cmd==='reply'?'Re: ':'Fwd: ')+subject.replace(/^(Re:|Fwd:)\s*/i,''),
            body:(p.body || '')+'\n\n--- Original message ---\nFrom: '+message.sender()+'\nSubject: '+subject+'\n\n'+quote,sender:sender,to:[],cc:[],bcc:[]};
        if (cmd==='forward') fields.to=p.to;
        else {
            var address=app.extractAddressFrom(message.replyTo() || message.sender());
            if (address) fields.to=[address];
            if (p.reply_all) {
                var own=account.emailAddresses().map(function(s){return s.toLowerCase();});
                function add(values,target) {values.forEach(function(r){var a=r.address();if(own.indexOf(a.toLowerCase())<0 && fields.to.indexOf(a)<0 && fields.cc.indexOf(a)<0) target.push(a);});}
                add(message.toRecipients(),fields.to);add(message.ccRecipients(),fields.cc);
            }
        }
        if (cmd==='forward' && (message.mailAttachments() || []).length) throw new Error('This message has attachments. Save them and create an explicit forwarding draft with attachment paths; files are not silently dropped.');
        return createDraft(app,account,fields);
    }
    if (cmd === 'attachments') return {attachments: message.mailAttachments().map(function (a) {return {id: a.id(), name: a.name(), mime_type: a.mimeType(), size: a.fileSize(), downloaded: a.downloaded()};})};
    if (cmd === 'save-attachment') {
        var attachment = exact(message.mailAttachments(), p.attachment_id, 'Attachment'); app.save(attachment, {in: Path(p.destination)}); return {saved: true, path: p.destination};
    }
    throw new Error('Unsupported Mail command.');
}
var contactFields = {first_name:'firstName', middle_name:'middleName', last_name:'lastName', nickname:'nickname', organization:'organization', department:'department', job_title:'jobTitle', title:'title', suffix:'suffix', note:'note', home_page:'homePage', company:'company', birth_date:'birthDate'};
function contactInfo(person, detail) {
    var result = {id: person.id(), name: person.name(), first_name: person.firstName(), last_name: person.lastName(), organization: person.organization()};
    if (detail) {
        Object.keys(contactFields).forEach(function (key) {var value = person[contactFields[key]](); result[key] = key === 'birth_date' ? dateString(value) : value;});
        ['emails','phones','urls'].forEach(function (key) {result[key] = person[key]().map(function (x) {return {label: x.label(), value: x.value()};});});
        result.addresses = person.addresses().map(function (a) {return {label:a.label(), street:a.street(), city:a.city(), state:a.state(), zip:a.zip(), country:a.country(), country_code:a.countryCode()};});
        result.groups = person.groups().map(function (g) {return {id:g.id(), name:g.name()};});
    }
    return result;
}
function applyContact(app, person, fields) {
    Object.keys(fields).forEach(function (key) {
        if (contactFields[key]) person[contactFields[key]] = key === 'birth_date' && fields[key] ? new Date(fields[key] + 'T12:00:00') : fields[key];
        else if (['emails','phones','urls','addresses'].indexOf(key) < 0) throw new Error('Unsupported contact field: ' + key);
    });
    [['emails','Email'],['phones','Phone'],['urls','Url'],['addresses','Address']].forEach(function (spec) {
        if (fields[spec[0]] === undefined) return;
        person[spec[0]]().forEach(function (x) {app.delete(x);});
        fields[spec[0]].forEach(function (props) {
            if (spec[0] === 'addresses') {props = Object.assign({}, props); props.countryCode = props.country_code; delete props.country_code;}
            person[spec[0]].push(app[spec[1]](props));
        });
    });
    app.save(); return contactInfo(person, true);
}
function contactsCommand(app, cmd, p) {
    if (cmd === 'list' || cmd === 'search') {
        var pg = page(p), collection = p.group_id ? exact(app.groups(), p.group_id, 'Group').people : app.people;
        var people = collection();
        if (cmd === 'search') {
            var query = required(p.query,'Query').toLowerCase();
            // Bulk native reads avoid one Apple event per property per contact.
            var names=collection.name(), orgs=collection.organization(), emails=collection.emails.value(), phones=collection.phones.value();
            people=people.filter(function (person,index) {return (String(names[index])+' '+String(orgs[index])+' '+String(emails[index])+' '+String(phones[index])).toLowerCase().indexOf(query)>=0;});
        }
        return {total: people.length, offset: pg.offset, contacts: people.slice(pg.offset, pg.offset + pg.limit).map(function (p) {return contactInfo(p,false);})};
    }
    if (cmd === 'groups') return {groups: app.groups().map(function (g) {return {id:g.id(), name:g.name(), count:g.people().length};})};
    if (cmd === 'create-group') {var group = app.Group({name:required(p.name,'Name')}); app.groups.push(group); app.save(); return {id:group.id(), name:group.name()};}
    if (cmd === 'rename-group') {var group = exact(app.groups(),p.group_id,'Group'); group.name=required(p.name,'Name'); app.save(); return {id:group.id(), name:group.name()};}
    if (cmd === 'delete-group') {app.delete(exact(app.groups(),p.group_id,'Group')); app.save(); return {deleted:true,id:p.group_id};}
    if (cmd === 'create') {
        var person = app.Person({firstName:p.fields.first_name || '', lastName:p.fields.last_name || '', organization:p.fields.organization || ''});
        app.people.push(person); return applyContact(app,person,p.fields);
    }
    var person = identified(app.people,p.contact_id,'Contact');
    if (cmd === 'read') return contactInfo(person,true);
    if (cmd === 'vcard') return {id:person.id(), vcard:person.vcard()};
    if (cmd === 'edit') return applyContact(app,person,p.fields);
    if (cmd === 'delete') {app.delete(person); app.save(); return {deleted:true,id:p.contact_id};}
    if (cmd === 'add-to-group' || cmd === 'remove-from-group') {
        var group = exact(app.groups(),p.group_id,'Group');
        if (cmd === 'add-to-group') app.add(person,{to:group}); else app.remove(person,{from:group});
        app.save(); return {id:p.contact_id, group_id:p.group_id, action:cmd};
    }
    throw new Error('Unsupported Contacts command.');
}
function playlistFor(app, id) {
    required(id,'Playlist ID');
    var found=app.playlists().filter(function (p) {return p.persistentID()===id;});
    if (found.length!==1) throw new Error('Playlist not found uniquely.'); return found[0];
}
function trackInfo(t) {return {id:t.persistentID(), name:t.name(), artist:t.artist(), album:t.album(), duration:t.duration(), rating:t.rating()};}
function trackFor(app,id,playlist) {
    required(id,'Track ID'); var found=(playlist ? playlist.tracks : app.tracks).whose({persistentID:id})();
    if (found.length!==1) throw new Error('Track not found uniquely in the selected library/playlist.'); return found[0];
}
function editablePlaylist(app,id) {
    var playlist=playlistFor(app,id);
    var users=app.userPlaylists().filter(function (p) {return p.persistentID()===id;});
    if (users.length!==1 || users[0].smart() || users[0].genius() || String(playlist.specialKind()).toLowerCase() !== 'none') throw new Error('Select an ordinary user playlist; library, smart and special playlists are read-only.');
    return playlist;
}
function musicState(app) {
    var state={state:app.playerState(), volume:app.soundVolume(), mute:app.mute(), shuffle:app.shuffleEnabled(), repeat:app.songRepeat(), position:app.playerPosition(), track:null};
    try {state.track=trackInfo(app.currentTrack());} catch(e) {if(e.errorNumber!==-1728 && e.errorNumber!==-1719) throw e;}
    return state;
}
function musicCommand(app,cmd,p) {
    if (cmd==='state') return musicState(app);
    if (cmd==='playlists') return {playlists:app.playlists().map(function (x) {return {id:x.persistentID(), name:x.name(), special_kind:x.specialKind()};})};
    if (cmd==='tracks' || cmd==='search') {
        var pg=page(p), playlist=p.playlist_id ? playlistFor(app,p.playlist_id) : app.libraryPlaylists.at(0);
        var tracks=cmd==='search' ? app.search(playlist,{for:required(p.query,'Query'),only:'all'}) : playlist.tracks();
        return {total:tracks.length,offset:pg.offset,tracks:tracks.slice(pg.offset,pg.offset+pg.limit).map(trackInfo)};
    }
    if (cmd==='read-track') return trackInfo(trackFor(app,p.track_id));
    if (cmd==='play') {
        if (p.track_id) app.play(trackFor(app,p.track_id,p.playlist_id ? playlistFor(app,p.playlist_id):null));
        else if (p.playlist_id) app.play(playlistFor(app,p.playlist_id)); else app.play();
        return musicState(app);
    }
    if (['pause','stop','resume','next','previous'].indexOf(cmd)>=0) {
        app[{next:'nextTrack',previous:'previousTrack'}[cmd] || cmd](); return musicState(app);
    }
    if (cmd==='settings') {
        if (p.volume!==undefined) app.soundVolume=p.volume;
        if (p.mute!==undefined) app.mute=p.mute;
        if (p.shuffle!==undefined) app.shuffleEnabled=p.shuffle;
        if (p.repeat!==undefined) app.songRepeat=p.repeat;
        if (p.position!==undefined) app.playerPosition=p.position;
        ObjC.import("Foundation"); $.NSThread.sleepForTimeInterval(0.2);
        return musicState(app);
    }
    if (cmd==='create-playlist') {var playlist=app.make({new:'userPlaylist',withProperties:{name:required(p.name,'Name')}}); return {id:playlist.persistentID(),name:playlist.name()};}
    if (cmd==='rename-playlist') {var playlist=editablePlaylist(app,p.playlist_id); playlist.name=required(p.name,'Name'); return {id:playlist.persistentID(),name:playlist.name()};}
    if (cmd==='delete-playlist') {app.delete(editablePlaylist(app,p.playlist_id)); return {deleted:true,id:p.playlist_id};}
    if (cmd==='add-track' || cmd==='remove-track') {
        var playlist=editablePlaylist(app,p.playlist_id);
        if (cmd==='add-track') app.duplicate(trackFor(app,p.track_id),{to:playlist}); else app.delete(trackFor(app,p.track_id,playlist));
        return {playlist_id:p.playlist_id,track_id:p.track_id,action:cmd};
    }
    if (cmd==='edit-track') {
        var track=trackFor(app,p.track_id);
        ['rating','favorited','disliked'].forEach(function (key) {if (p[key]!==undefined) track[key]=p[key];}); return trackInfo(track);
    }
    throw new Error('Unsupported Music command.');
}
function dispatch(appName, command, p) {
    var names={notes:'Notes',mail:'Mail',contacts:'Contacts',music:'Music'};
    if (!names[appName]) throw new Error('Choose notes, mail, contacts or music.');
    var app=Application(names[appName]);
    return {notes:notesCommand,mail:mailCommand,contacts:contactsCommand,music:musicCommand}[appName](app,command,p);
}
function run(argv) {
    var app=argv[0], cmd=argv[1], p={};
    if (!cmd) throw new Error('Usage: apple-apps APP COMMAND JSON or legacy positional read arguments.');
    if (argv[2]==='--json-stdin') {
        ObjC.import('Foundation');
        var data=$.NSFileHandle.fileHandleWithStandardInput.readDataToEndOfFile;
        p=JSON.parse(ObjC.unwrap($.NSString.alloc.initWithDataEncoding(data,$.NSUTF8StringEncoding)));
    } else if (argv[2] && argv[2][0]==='{') p=JSON.parse(argv[2]);
    else if (app==='notes' || app==='mail') {
        p.account_id=argv[2];
        if (app==='notes') {
            if(cmd==='list') p.limit=argv[3]===undefined ? 10:Number(argv[3]);
            if(cmd==='read') {p.note_id=argv[3];p.format=argv[4]||'plain';}
        } else {
            p.mailbox=argv[3];
            if(cmd==='list') p.limit=argv[4]===undefined ? 10:Number(argv[4]);
            if(cmd==='read') p.message_id=Number(argv[4]);
        }
    }
    return JSON.stringify(dispatch(app,cmd,p));
}
