-- Fixed native Mail commands. Body data is read from a private UTF-8 file;
-- IDs and attachment paths are literal arguments, never AppleScript source.
on run arguments
    if item 1 of arguments is "--attach" then
        set draftID to item 2 of arguments as integer
        set filesToAttach to {}
        repeat with attachmentPath in items 3 thru -1 of arguments
            set end of filesToAttach to (POSIX file (attachmentPath as text)) as alias
        end repeat
        tell application "Mail"
            set draft to first outgoing message whose id is draftID
        end tell
        my attachFiles(draft, filesToAttach)
        return draftID
    end if
    if item 1 of arguments is not "--reply" then
        if item 2 of arguments is not "--discard" then error "Unsupported compose operation."
        set draftID to item 1 of arguments as integer
        tell application "Mail"
            set discardedDraft to first outgoing message whose id is draftID
            set visible of discardedDraft to true
            close discardedDraft saving no
        end tell
        return
    end if

    set accountID to item 2 of arguments
    set sourceID to item 3 of arguments as integer
    set replyAll to item 4 of arguments is "true"
    set bodyFile to POSIX file (item 5 of arguments)
    set bodyText to read bodyFile as «class utf8»
    set pathCount to item 6 of arguments as integer
    set mailboxComponents to items 7 thru (6 + pathCount) of arguments
    set attachmentStart to 7 + pathCount
    set attachmentAliases to {}
    if (count of arguments) >= attachmentStart then
        repeat with attachmentPath in items attachmentStart thru -1 of arguments
            set end of attachmentAliases to (POSIX file (attachmentPath as text)) as alias
        end repeat
    end if

    tell application "Mail"
        set selectedBox to first account whose id is accountID
        repeat with componentName in mailboxComponents
            set selectedBox to first mailbox of selectedBox whose name is (componentName as text)
        end repeat
        set sourceMessage to first message of selectedBox whose id is sourceID
        set draft to reply sourceMessage opening window true reply to all replyAll
        activate
        -- Allow Mail's native compose editor and contents element to settle.
        delay 1
        set content of draft to bodyText
        delay 1
        my attachFiles(draft, attachmentAliases)
        save draft
        delay 1
        return id of draft
    end tell
end run

-- Resolve content once. Re-resolving it per file rebuilds Mail's text storage
-- and can replace the previously inserted attachment on current macOS.
on attachFiles(draft, filesToAttach)
    tell application "Mail"
        tell content of draft
            repeat with attachmentFile in filesToAttach
                make new attachment with properties {file name:attachmentFile} at after last paragraph
                delay 1
            end repeat
        end tell
        save draft
    end tell
end attachFiles
