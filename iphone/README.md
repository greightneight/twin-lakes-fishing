# Twin Lakes for iPhone

The whole map lives inside the app, so it opens with no signal. Only the forecast and storm warnings need one.

## Put it on your phone

1. Install Xcode, Apple's free app builder. Open it once and say yes to the iOS download.
2. Double-click `iphone/TwinLakes.xcodeproj`.
3. In Xcode, open **Settings**, then **Accounts**, and sign in with your Apple ID.
4. Click **TwinLakes** at the top of the left column, then **Signing & Capabilities**. Pick your name under **Team**.
5. Plug in your iPhone and tap **Trust** on it.
6. On the phone, open **Settings**, **Privacy & Security**, **Developer Mode**, and turn it on. The phone restarts.
7. Pick your phone at the top of Xcode and press the play button.
8. If the phone says the developer isn't trusted, open **Settings**, **General**, **VPN & Device Management**, tap your Apple ID, then **Trust**.

With a free Apple ID the app stops opening after 7 days. Press play again to renew it. Don't delete the app, because that deletes the catches.

## Give it to the family

This needs the paid Apple Developer Program. TestFlight, Apple's test app, sends everyone a link. Each version lasts 90 days, so send a new one before that.

## What it keeps on the phone

- The catches, and a copy from each day it was used, for the last 14 of those days. If the file is ever damaged, the app goes back to the newest good copy.
- The pictures. They are not in the daily copies.
- Nothing is sent anywhere except the forecast request, which uses the lake's location, not yours.

GPS keeps drawing the trail with the screen off, but only while a fishing day is going. Closing the app all the way stops it.

## For whoever works on this next

- The app shows `app/look/` as is. Edit the page there, never a copy.
- `Vault.swift` saves, `Locator.swift` is GPS, `Shell.swift` joins them to the page.
- `test/run.sh <empty folder>` runs the real code on a Mac, with the internet blocked. It does not need Xcode.
- `make-icon.py` draws the icon from the depth map.
