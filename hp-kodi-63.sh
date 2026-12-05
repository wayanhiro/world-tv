#!/bin/bash
# 63: repair launcher lock inheritance, avoid forced full-screen; preserve the existing profile.
set -eu
umask 077
R="$HOME"; L="$R/.local/state/worldtv"; B="$R/.local/bin/worldtv-kodi-trial61"
H="$(cat "$L/play61-profile.txt")"
case "$H" in "$L"/play61.*/home) ;; *) echo '想定外のプロファイル'; exit 1;; esac
test -d "$H/.kodi/userdata" && test -f "$B"
T="$(mktemp -d "$L/final63.XXXXXX")"
echo '=== 作業63 起動不良の診断 ==='
free -m
df -h "$R"
vmstat 1 3
ps -eo pid,comm,stat,pcpu,pmem --sort=-pcpu | head -n 12
echo '=== 二重起動ロック ==='
python3 - "$L/trial61.lock" <<'PY'
import os,sys
from pathlib import Path
lock=sys.argv[1]
for p in Path("/proc").iterdir():
    if not p.name.isdigit(): continue
    try:
        if p.stat().st_uid!=os.getuid(): continue
        for fd in (p/"fd").iterdir():
            try:
                if os.readlink(fd)==lock:
                    print("lock FD:",p.name,(p/"comm").read_text().strip(),fd.name)
            except OSError: pass
    except OSError: pass
PY
echo '=== 自動起動の一時停止 ==='
A="$R/.config/autostart/worldtv-repaired-fullscreen.desktop"
if [ -f "$A" ]; then mv "$A" "$T/autostart.desktop"; echo '作業62の全画面自動起動を一時停止'; fi
if pgrep -u "$(id -u)" -x kodi.bin >/dev/null; then
    echo 'Kodiが残っています。設定変更はせず停止。通常のLinux再起動後にこの作業を再実行してください。'
    exit 1
fi
cp -p "$B" "$T/launcher.before"
python3 - "$B" "$H/.kodi/userdata/guisettings.xml" "$T" <<'PY'
from pathlib import Path
import sys,shutil,os,xml.etree.ElementTree as ET
b,g,t=map(Path,sys.argv[1:])
s=b.read_text()
fix=[
("flock -n 9 || exit 1","flock -n 9 || { echo 'Kodi起動ロックが残っています。Linuxを再起動してください。'; exit 1; }"),
("fcitx5 -d >/dev/null 2>&1 || true","fcitx5 -d 9>&- >/dev/null 2>&1 || true"),
('kodi "${args[@]}"','kodi "${args[@]}" 9>&-'),
]
for old,new in fix:
    if new in s: continue
    if s.count(old)!=1: raise SystemExit("起動スクリプトが想定と異なります。変更中止")
    s=s.replace(old,new)
if not g.is_file(): raise SystemExit("GUI設定なし。変更中止")
root=ET.parse(g).getroot()
items=[x for x in root.iter("setting") if x.get("id")=="videoscreen.screenmode"]
if len(items)!=1: raise SystemExit("画面モード設定が特定できないため変更中止")
x=items[0]
print("従来の画面モード:", "WINDOW" if x.text=="WINDOW" else "fullscreen/other")
shutil.copy2(g,t/"guisettings.before.xml")
x.text="WINDOW"
x.set("default","false")
tmp=g.with_name("guisettings.final63.tmp")
ET.ElementTree(root).write(tmp,encoding="utf-8",xml_declaration=True)
os.chmod(tmp,g.stat().st_mode&0o777)
os.replace(tmp,g)
tmp=b.with_name(b.name+".final63.tmp")
tmp.write_text(s)
os.chmod(tmp,0o700)
os.replace(tmp,b)
print("ロックFDの子プロセス継承を防止・ウィンドウ表示を指定")
PY
bash -n "$B"
echo "バックアップ: $T"
echo '作業63 完了。Linuxを通常再起動し、Kodi 修復版（全画面ではない方）を起動。ウィンドウを最大化して使用。'
