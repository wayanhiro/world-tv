#!/usr/bin/env bash
# Install permanent WORLD TV remote control for the current desktop user.
# No router, pairing, Kodi profile, auto-login or package changes.
set -euo pipefail
[ "$(id -u)" -ne 0 ] || { echo 'Run as desktop user, not root'; exit 1; }
SRC="$(cd "$(dirname "$0")" && pwd)"
OLD="$HOME/.local/state/worldtv-v2/trial79"
DEST="$HOME/.local/lib/worldtv-v2"
RULE="/etc/udev/rules.d/99-worldtv-remote-v2.rules"
SERVICE="$HOME/.config/systemd/user/worldtv-remote-v2.service"
AUTO="$HOME/.config/autostart/worldtv-remote-v2.desktop"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
if pgrep -f '[w]orldtv-remote[0-9]+\..*/capture.py' >/dev/null; then
  echo '前の試験を終了してから実行してください'; exit 1
fi
test -f "$OLD/trial-config.json"
test -x "$HOME/.local/bin/worldtv-kodi-trial61"
H="$(cat "$HOME/.local/state/worldtv/play61-profile.txt")"
test -f "$H/.kodi/userdata/keymaps/zz-worldtv-remote81.xml"
test -n "$DISPLAY"
python3 -m py_compile "$SRC/remote-permanent.py" "$SRC/worldtv-v2.py"
python3 -c 'import evdev, tkinter'
command -v xdotool >/dev/null
systemctl --user show-environment >/dev/null
echo 'リモコンの中央ボタンを一度押してください（最大30秒）'
python3 - "$TMP" "$OLD/trial-config.json" <<'PY'
import getpass,json,re,sys,time
from pathlib import Path
tmp=Path(sys.argv[1])
user=getpass.getuser()
if not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9_-]*",user): raise SystemExit("Unsupported username")
deadline=time.monotonic()+30
while True:
    rows=[]
    for p in Path("/sys/class/input").glob("event*"):
        try:
            name=(p/"device/name").read_text().strip()
            bus=(p/"device/id/bustype").read_text().strip()
            uniq=(p/"device/uniq").read_text().strip()
            if bus=="0005" and re.fullmatch(r"Amazon Fire TV Remote(?: (?:Keyboard|Consumer Control))?",name,re.I):
                rows.append((p.name,name,uniq))
        except OSError: pass
    if rows or time.monotonic()>=deadline: break
    time.sleep(.5)
ids={r[2].lower() for r in rows}
if len(ids)!=1 or not re.fullmatch(r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}",next(iter(ids))):
    raise SystemExit("Unique paired Bluetooth remote identity not verified; no installation")
rules=[]
for _,name,uniq in sorted(set(rows)):
    line='SUBSYSTEM=="input", KERNEL=="event*", ATTRS{name}=="'+name+'", ATTRS{uniq}=="'+uniq+'", OWNER:="'+user+'", MODE:="0600"'
    if line not in rules: rules.append(line)
(tmp/"rule").write_text("\n".join(rules)+"\n")
(tmp/"nodes").write_text("\n".join(r[0] for r in rows)+"\n")
c=json.loads(Path(sys.argv[2]).read_text())
c["remote_identity"]=next(iter(ids))
c["launch_via_systemd"]=True
(tmp/"config").write_text(json.dumps(c,indent=2)+"\n")
print("Paired remote identity verified; input nodes:",len(rows))
PY
cat > "$TMP/session-start.sh" <<'SH'
#!/usr/bin/env bash
set -eu
systemctl --user import-environment DISPLAY
if printenv XAUTHORITY >/dev/null && [ -n "$XAUTHORITY" ]; then
  systemctl --user import-environment XAUTHORITY
else
  systemctl --user unset-environment XAUTHORITY
fi
systemctl --user start worldtv-remote-v2.service
if [ "$1" = "login" ] && [ -f "$HOME/.local/lib/worldtv-v2/auto-kodi" ]; then
  # Start once per desktop login, never on remote reconnect or force stop.
  /usr/bin/python3 "$HOME/.local/lib/worldtv-v2/remote-permanent.py" start
fi
SH
cat > "$TMP/service" <<'UNIT'
[Unit]
Description=World TV dedicated Fire TV remote
[Service]
Type=exec
ExecStart=/usr/bin/python3 -u %h/.local/lib/worldtv-v2/remote-permanent.py session
Restart=on-failure
RestartSec=3
TimeoutStopSec=8
NoNewPrivileges=yes
UNIT
python3 - "$TMP/autostart" <<'PY'
from pathlib import Path
import sys
p=str(Path.home()/".local/lib/worldtv-v2/session-start.sh")
if any(ch in p for ch in '"\\\n%'): raise SystemExit("Unsupported home path")
Path(sys.argv[1]).write_text('[Desktop Entry]\nType=Application\nName=World TV Remote\nExec="'+p+'" login\nTerminal=false\nX-GNOME-Autostart-enabled=true\n')
PY
bash -n "$TMP/session-start.sh"
# Do not overwrite conflicting existing settings, even on a second run.
check_same() {
  if [ -e "$2" ] && ! cmp -s "$1" "$2"; then
    echo "Existing different file: $(basename "$2"); no overwrite"; exit 1
  fi
}
check_same "$SRC/remote-permanent.py" "$DEST/remote-permanent.py"
check_same "$SRC/worldtv-v2.py" "$DEST/worldtv-v2.py"
check_same "$TMP/config" "$DEST/trial-config.json"
check_same "$TMP/session-start.sh" "$DEST/session-start.sh"
check_same "$TMP/service" "$SERVICE"
check_same "$TMP/autostart" "$AUTO"
# Avoid two competing Kodi autostart entries. Hidden entries are ignored.
python3 - "$TMP/auto-kodi" <<'PY'
from pathlib import Path
import sys,re
from configparser import ConfigParser
active=[]
for f in (Path.home()/".config/autostart").glob("*.desktop"):
    if f.name=="worldtv-remote-v2.desktop": continue
    c=ConfigParser(interpolation=None,strict=False)
    try:
        c.read(f)
        d=c["Desktop Entry"]
        if d.get("Hidden","false").lower()=="true" or d.get("X-GNOME-Autostart-enabled","true").lower()=="false" or d.get("X-XFCE-Autostart-enabled","true").lower()=="false": continue
        if re.search(r"kodi|worldtv",d.get("Exec",""),re.I): active.append(f.name)
    except Exception: continue
if active:
    print("Existing active Kodi autostart found; V2 will start remote only:",", ".join(active))
else:
    Path(sys.argv[1]).touch()
    print("Kodi autostart enabled for desktop login")
PY
sudo -v
NEW=0
if sudo test -e "$RULE"; then
  sudo cmp -s "$TMP/rule" "$RULE" || { echo 'Existing remote udev rule differs; no overwrite'; exit 1; }
else
  sudo install -m 0644 -o root -g root "$TMP/rule" "$RULE"
  NEW=1
fi
sudo udevadm control --reload-rules
while IFS= read -r p; do sudo udevadm trigger --action=change "/sys/class/input/$p" || true; done < "$TMP/nodes"
sudo udevadm settle --timeout=10 || true
if ! python3 - "$TMP/nodes" <<'PY'
import os,sys
from pathlib import Path
for n in Path(sys.argv[1]).read_text().splitlines():
    fd=os.open("/dev/input/"+n,os.O_RDONLY|os.O_NONBLOCK)
    os.close(fd)
print("Desktop user can read paired remote; no root runtime needed")
PY
then
  if [ "$NEW" -eq 1 ]; then
    sudo rm -f -- "$RULE"
    sudo udevadm control --reload-rules
    while IFS= read -r p; do sudo udevadm trigger --action=change "/sys/class/input/$p" || true; done < "$TMP/nodes"
  fi
  echo 'Remote permission check failed; service not installed'; exit 1
fi
mkdir -p "$DEST" "$(dirname "$SERVICE")" "$(dirname "$AUTO")"
install -m 0700 "$SRC/remote-permanent.py" "$DEST/remote-permanent.py"
install -m 0600 "$SRC/worldtv-v2.py" "$DEST/worldtv-v2.py"
install -m 0600 "$TMP/config" "$DEST/trial-config.json"
install -m 0700 "$TMP/session-start.sh" "$DEST/session-start.sh"
install -m 0644 "$TMP/service" "$SERVICE"
install -m 0644 "$TMP/autostart" "$AUTO"
if [ -e "$TMP/auto-kodi" ]; then
  touch "$DEST/auto-kodi"
else
  rm -f "$DEST/auto-kodi"
fi
systemctl --user daemon-reload
"$DEST/session-start.sh" install
sleep 2
systemctl --user is-active worldtv-remote-v2.service
journalctl --user -u worldtv-remote-v2.service -n 12 --no-pager -o cat
echo '=== 作業85 / 常設リモコン導入完了 ==='
echo 'Reboot not required. Kodi starts automatically on next desktop login (if no conflicting entry).'
echo 'Stop remote: systemctl --user stop worldtv-remote-v2.service'
