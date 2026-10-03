#!/bin/zsh
set -euo pipefail
cd "${0:A:h}"
mkdir -p Sirish.app/Contents/MacOS
xcrun swiftc main.swift -o Sirish.app/Contents/MacOS/Sirish -framework EventKit
cp Info.plist Sirish.app/Contents/Info.plist
codesign --force --sign - Sirish.app
print 'Built Sirish.app. Run ./sirish calendar calendars to check access.'
