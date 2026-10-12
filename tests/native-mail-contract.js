// Run with osascript. This tests native bridge behavior with a fake Mail application:
// no account, SMTP server, or network is used and no message can be transmitted.
function run(argv) {
    ObjC.import('Foundation');
    var source=ObjC.unwrap($.NSString.stringWithContentsOfFileEncodingError(argv[0],$.NSUTF8StringEncoding,null));
    var drafts=[], nextID=1, sends=0, accept=true;
    function assert(ok,message) {if(!ok) throw new Error(message);}
    function property(obj,name,value) {
        Object.defineProperty(obj,name,{get:function(){return function(){return value;};},set:function(next){value=next;},configurable:true});
    }
    function recipients() {var items=[];function collection(){return items.slice();}collection.push=function(value){items.push(value);};return collection;}
    function recipient(p) {var obj={};property(obj,'address',p.address);property(obj,'name','');return obj;}
    var account={id:function(){return 'account';},enabled:function(){return true;},emailAddresses:function(){return ['sender@example.invalid'];}};
    var mail={accounts:function(){return [account];},extractAddressFrom:function(value){return value;},ToRecipient:recipient,CcRecipient:recipient,BccRecipient:recipient,
        OutgoingMessage:function(p){var d={id:function(){return nextID++;}};var id=nextID++;d.id=function(){return id;};['subject','sender','content','visible'].forEach(function(k){property(d,k,p[k]);});d.toRecipients=recipients();d.ccRecipients=recipients();d.bccRecipients=recipients();return d;},
        save:function(){},delete:function(){},send:function(){sends++;return accept;}};
    mail.make=function(p){var d=mail.OutgoingMessage(p.withProperties);drafts.push(d);return d;};
    function outgoing(){return drafts.slice();}outgoing.push=function(d){drafts.push(d);};mail.outgoingMessages=outgoing;
    var dispatch=(new Function('Application','Path',source+'\nreturn dispatch;'))(function(name){assert(name==='Mail','Wrong application');return mail;},function(path){return path;});
    var draft=dispatch('mail','create-draft',{account_id:'account',subject:'Test',body:'literal $(whoami)',to:['one@example.invalid'],cc:['two@example.invalid'],bcc:['three@example.invalid']});
    assert(sends===0,'Creating draft sent email');
    assert(draft.to.length===1 && draft.cc.length===1 && draft.bcc.length===1,'Recipients were lost');
    assert(draft.sender==='sender@example.invalid','Sender not bound to account');
    var sent=dispatch('mail','send-draft',{account_id:'account',draft_id:draft.id});
    assert(sends===1 && sent.accepted_by_mail && !sent.delivery_verified,'Mail acceptance incorrectly reported');
    accept=false;var failed=false;
    try{dispatch('mail','send-draft',{account_id:'account',draft_id:draft.id});}catch(e){failed=true;}
    assert(failed,'False send response reported success');
    // Received messages use native reply-all. Saved drafts are refused instead
    // of invoking a reply operation that can block on Mail's editor.
    var message={id:function(){return 7;},subject:function(){return 'Original';},content:function(){return 'Quoted text';},sender:function(){return 'source@example.invalid';},replyTo:function(){return 'reply@example.invalid';},toRecipients:function(){return [recipient({address:'sender@example.invalid'}),recipient({address:'other@example.invalid'})];},ccRecipients:function(){return [recipient({address:'cc@example.invalid'})];},mailAttachments:function(){return [];}};
    var box={name:function(){return 'INBOX';},mailboxes:function(){return [];}};
    function messages(){return [message];}messages.byId=function(){return message;};box.messages=messages;
    account.mailboxes=function(){return [box];};mail.extractAddressFrom=function(value){return value;};
    var refused=false;
    try{dispatch('mail','reply',{account_id:'account',mailbox:'INBOX',message_id:7,body:'Reply text',reply_all:true});}catch(e){refused=String(e).indexOf('MCP reply_mail_message')>=0;}
    assert(refused,'Low-level bridge created an unfilled reply');
    var makesBefore=drafts.length;
    dispatch('mail','edit-draft',{account_id:'account',draft_id:draft.id,subject:'Edited subject'});
    assert(drafts.length===makesBefore,'Editing rebuilt a native compose');
    var forwarded=dispatch('mail','forward',{account_id:'account',mailbox:'INBOX',message_id:7,body:'Forward text',to:['forward@example.invalid']});
    assert(forwarded.content.indexOf('Forward text')>=0 && forwarded.to[0].address==='forward@example.invalid','Forward content or recipient lost');
    assert(sends===2,'Reply/forward draft unexpectedly sent');
    var before=drafts.length;
    try{dispatch('mail','send',{account_id:'account',sender:'wrong@example.invalid',to:['one@example.invalid']});throw new Error('Wrong sender accepted');}catch(e){assert(String(e).indexOf('Sender must')>=0,'Wrong sender error');}
    assert(drafts.length===before,'Invalid sender created a draft');
    var locked={passwordProtected:function(){return true;}};
    var unlocked=(new Function(source+'\nreturn unlocked;'))();
    try{unlocked(locked);throw new Error('Protected note allowed');}catch(e){assert(String(e).indexOf('protected notes')>=0,'Protection check missing');}
    return JSON.stringify({draft_does_not_send:true,recipient_fields_preserved:true,sender_bound_to_account:true,send_acknowledgement_checked:true,send_failure_surfaces:true,protected_notes_refused:true,reply_forward_preparation_verified:true});
}
