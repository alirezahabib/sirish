// macOS JavaScript for Automation. Direct app data scripting; no UI automation.
function run(argv) {
    var appName = argv[0], command = argv[1];
    if (['notes', 'mail'].indexOf(appName) < 0 || !command) {
        throw new Error('Usage: apple-apps notes|mail accounts|folders|mailboxes|list|read [arguments]');
    }
    var app = Application(appName === 'notes' ? 'Notes' : 'Mail');
    var accounts = app.accounts();
    if (command === 'accounts') {
        return JSON.stringify({accounts: accounts.map(function (account) {
            var result = {id: account.id(), name: account.name()};
            if (appName === 'notes') {
                result.folder_count = account.folders().length;
                result.note_count = account.notes().length;
            } else {
                result.enabled = account.enabled();
                result.mailbox_count = account.mailboxes().length;
            }
            return result;
        })});
    }
    var matching = accounts.filter(function (a) { return a.id() === argv[2]; });
    if (matching.length !== 1) throw new Error('Select an exact account ID returned by accounts.');
    var account = matching[0];
    function limit(value) {
        var count = value === undefined ? 10 : Number(value);
        if (!Number.isInteger(count) || count < 1 || count > 50) throw new Error('Limit must be 1–50.');
        return count;
    }
    if (appName === 'notes') {
        if (command === 'folders') {
            return JSON.stringify({folders: account.folders().map(function (f) {
                return {id: f.id(), name: f.name(), note_count: f.notes().length};
            })});
        }
        var notes = account.notes();
        if (command === 'list') {
            return JSON.stringify({total: notes.length, notes: notes.slice(0, limit(argv[3])).map(function (n) {
                return {id: n.id(), title: n.name(), folder: n.container().name(), password_protected: n.passwordProtected()};
            })});
        }
        if (command === 'read') {
            var found = notes.filter(function (n) { return n.id() === argv[3]; });
            if (found.length !== 1) throw new Error('Note not found in the selected account.');
            var note = found[0], format = argv[4] || 'plain';
            if (format !== 'plain' && format !== 'html') throw new Error('Format must be plain or html.');
            if (note.passwordProtected()) throw new Error('This helper does not unlock protected notes.');
            return JSON.stringify({id: note.id(), title: note.name(), format: format, content: format === 'html' ? note.body() : note.plaintext()});
        }
    } else {
        if (command === 'mailboxes') {
            return JSON.stringify({mailboxes: account.mailboxes().map(function (b) {
                return {name: b.name(), unread_count: b.unreadCount()};
            })});
        }
        var boxes = account.mailboxes().filter(function (b) { return b.name() === argv[3]; });
        if (boxes.length !== 1) throw new Error('Select a unique mailbox name returned by mailboxes.');
        var box = boxes[0];
        function messageInfo(message) {
            return {id: message.id(), subject: message.subject(), sender: message.sender(), received: message.dateReceived(), read: message.readStatus()};
        }
        if (command === 'list') {
            var output = [], count = limit(argv[4]);
            for (var i = 0; i < count; i++) {
                var message = box.messages.at(i);
                try { message.id(); } catch (error) {
                    if (error.errorNumber === -1719 || error.errorNumber === -1728) break;
                    throw error;
                }
                output.push(messageInfo(message));
            }
            return JSON.stringify({messages: output});
        }
        if (command === 'read') {
            if (!/^\d+$/.test(argv[4] || '')) throw new Error('Use a numeric message ID from list.');
            var message = box.messages.byId(Number(argv[4]));
            var result = messageInfo(message);
            result.content = message.content();
            return JSON.stringify(result);
        }
    }
    throw new Error('Unsupported command. This helper provides read-only access.');
}
