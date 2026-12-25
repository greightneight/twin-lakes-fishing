#!/bin/bash
# Double-click to open the map on this Mac. Close this window to stop it.
cd "$(dirname "$0")/app" || exit 1
(sleep 1; open "http://localhost:8790/look/") &
exec python3 -m http.server 8790 --bind 127.0.0.1
