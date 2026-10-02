#!/bin/zsh
set -euo pipefail
cd "${0:A:h}"
mkdir -p CalendarHelper.app/Contents/MacOS
xcrun swiftc main.swift -o CalendarHelper.app/Contents/MacOS/CalendarHelper -framework EventKit
cp Info.plist CalendarHelper.app/Contents/Info.plist
codesign --force --sign - CalendarHelper.app
print 'Built CalendarHelper.app. Run ./calendar-helper calendars to check access.'
