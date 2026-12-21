#!/bin/sh
set -eu
folder=$(/usr/bin/osascript -e 'POSIX path of (choose folder with prompt "Choose a trusted project folder, or create a new folder for ODGI")')
cd "$folder"
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
exec "$HOME/.local/bin/odgi" ui
