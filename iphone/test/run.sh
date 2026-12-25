#!/bin/bash
# Tests the app on this Mac without Xcode and with the internet blocked. Usage: test/run.sh <empty scratch folder>
set -e; cd "$(dirname "$0")/.."; O="$1"; A="$O/Harness.app/Contents"; mkdir -p "$A/MacOS" "$O/data"
S=/Library/Developer/CommandLineTools/SDKs/MacOSX.sdk
swiftc -Onone -swift-version 5 -target arm64-apple-ios17.0-macabi -sdk $S -Fsystem $S/System/iOSSupport/System/Library/Frameworks -I $S/System/iOSSupport/usr/lib/swift -L $S/System/iOSSupport/usr/lib/swift TwinLakes/Vault.swift TwinLakes/Locator.swift TwinLakes/Shell.swift test/Harness.swift -o "$A/MacOS/Harness"
/usr/libexec/PlistBuddy -c "Add CFBundleIdentifier string lodge.twinlakes.harness" -c "Add CFBundleExecutable string Harness" -c "Add CFBundlePackageType string APPL" -c "Add CFBundleName string Harness" -c "Add LSMinimumSystemVersion string 14.0" -c "Add UIDeviceFamily array" -c "Add UIDeviceFamily:0 integer 2" "$A/Info.plist" >/dev/null
codesign -s - --force "$O/Harness.app" 2>/dev/null
"$A/MacOS/Harness" "$O/data" "$PWD/../app/look" & P=$!; (sleep 55; kill $P 2>/dev/null) >/dev/null 2>&1 & wait $P
