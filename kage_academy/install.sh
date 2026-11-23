#!/usr/bin/env bash
# Update 1.2: back up existing app/data; preserve academy.json.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP="$HOME/.local/share/kage-lab-academy/app"
DATA="$HOME/.local/share/kage-lab-academy"
LAUNCHERS="$HOME/.local/share/applications"
DESKTOP="${XDG_DESKTOP_DIR:-$HOME/Schreibtisch}"
if ! command -v python3 >/dev/null; then echo 'Python3 fehlt'; exit 1; fi
if ! python3 -c 'import tkinter' >/dev/null 2>&1; then
  echo 'Tkinter fehlt. Unter Ubuntu: sudo apt install python3-tk'; exit 1
fi
mkdir -p "$APP" "$DATA" "$LAUNCHERS"
BACKUP="$DATA/backups/update-1.2-$(date +%Y%m%d-%H%M%S)-$$"
mkdir -p "$BACKUP"
cp -a "$APP" "$BACKUP/app"
if [[ -f "$DATA/academy.json" ]]; then cp -a "$DATA/academy.json" "$BACKUP/academy.json"; fi
python3 -m unittest discover -s "$HERE" -p 'test_academy.py'
printf 'Sicherung: %s\n' "$BACKUP"
if [[ -f "$APP/academy.py" ]]; then
  cp -a "$APP/academy.py" "$APP/academy.py.pre-bridge-$(date +%Y%m%d-%H%M%S).bak"
fi
install -m 0644 "$HERE/academy.py" "$APP/academy.py"
install -m 0644 "$HERE/LERNPLAN.md" "$HERE/learning_plan.json" "$APP/"
for opt in missions journal bridge; do
  if [[ "$opt" == missions ]]; then
    filename="kage-lab-missionen.desktop"; name="RED TEAM JUNKIE – Missionen"; icon="applications-games"
  elif [[ "$opt" == journal ]]; then
    filename="kage-lab-journal.desktop"; name="RED TEAM JUNKIE – Lernjournal"; icon="accessories-text-editor"
  else
    filename="kage-lab-chatgpt.desktop"; name="RED TEAM JUNKIE – ChatGPT Brücke"; icon="applications-internet"
  fi
  cat > "$LAUNCHERS/$filename" <<EOF
[Desktop Entry]
Type=Application
Version=1.0
Name=$name
Comment=KAGE-LAB Academy – Learning by Doing
Exec=/usr/bin/env python3 $APP/academy.py --tab $opt
Icon=$icon
Terminal=false
Categories=Education;Development;
StartupNotify=true
EOF
  chmod 755 "$LAUNCHERS/$filename"
  if [[ -d "$DESKTOP" ]]; then
    cp "$LAUNCHERS/$filename" "$DESKTOP/$filename"
    chmod 755 "$DESKTOP/$filename"
  fi
done
python3 "$APP/academy.py" --check
printf '\nFertig. Apps unter Anwendungen suchen: RED TEAM JUNKIE\n'
printf 'Falls Desktop-Icons von GNOME noch nicht starten: Rechtsklick → Start erlauben.\n'
printf 'Daten: %s/academy.json\n' "$DATA"
