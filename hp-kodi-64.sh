#!/bin/bash
# 64: UI freezes also in windowed mode. Keep the repaired profile, try two reversible display changes.
set -eu
umask 077
L="$HOME/.local/state/worldtv"
H="$(cat "$L/play61-profile.txt")"
case "$H" in "$L"/play61.*/home) ;; *) echo '想定外のプロファイル'; exit 1;; esac
B="$HOME/.local/bin/worldtv-kodi-trial61"
G="$H/.kodi/userdata/guisettings.xml"
test -f "$G" && test -x "$B"
T="$(mktemp -d "$L/display64.XXXXXX")"
U="$(id -u)"
echo '=== 作業64 フリーズ時の診断（URLを出力しない） ==='
free -m
vmstat 1 3
ps -eo pid,comm,stat,pcpu,pmem --sort=-pcpu | head -n 10
for p in $(pgrep -u "$U" -x kodi.bin || true); do
    ps -L -p "$p" -o stat,wchan:32,comm > "$T/threads-$p.txt" || true
    awk 'NR>1{n[$1" "$2]++} END{for(k in n)print "thread",k,n[k]}' "$T/threads-$p.txt"
done
python3 - "$H/.kodi/temp/kodi.log" "$H/.kodi/temp/kodi.old.log" <<'PY'
from pathlib import Path
import sys
for p in map(Path,sys.argv[1:]):
    if not p.is_file(): continue
    lines=p.read_text(errors="replace").splitlines()
    keys=("VAAPI","VDPAU","XRANDR","GLX","CVideoPlayer","ERROR","FATAL","PVR","IPTV","exit")
    print(p.name, "last 150 lines:",dict((k,sum(k.lower() in s.lower() for s in lines[-150:])) for k in keys))
    for s in lines[-8:]:
        print("last:",s.split()[0] if s.split() else "",",".join(k for k in keys if k.lower() in s.lower()))
PY
journalctl -k -b --no-pager -n 2000 2>/dev/null | grep -Ei 'GPU HANG|GPU reset|i915.*(hang|reset|wedged)|Out of memory|I/O error' | cut -c1-180 | tail -n 12 || true
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    echo 'フリーズしたKodiを停止'
    timeout 3 kodi-send --action=Quit >/dev/null 2>&1 || true
    sleep 4
    if pgrep -u "$U" -x kodi.bin >/dev/null; then pkill -TERM -u "$U" -x kodi.bin || true; sleep 5; fi
    if pgrep -u "$U" -x kodi.bin >/dev/null; then echo '強制終了が必要'; pkill -KILL -u "$U" -x kodi.bin || true; sleep 2; fi
fi
if pgrep -u "$U" -x kodi.bin >/dev/null; then echo 'Kodi残存。設定変更せず停止'; exit 1; fi
cp -p "$G" "$T/guisettings.before.xml"
echo '=== 描画設定（バックアップ付き） ==='
old="$(xfconf-query -c xfwm4 -p /general/use_compositing)"
case "$old" in true|false) ;; *) echo 'コンポジタ設定を確認できないため中止'; exit 1;; esac
printf '%s\n' "$old" > "$T/compositing.before.txt"
python3 - "$G" <<'PY'
import sys,os,xml.etree.ElementTree as ET
from pathlib import Path
p=Path(sys.argv[1]); r=ET.parse(p)
nodes={x.get("id"):x for x in r.getroot().iter("setting") if x.get("id")}
x=nodes.get("videoplayer.usevaapi")
if x is None:
    print("VAAPI設定が存在しないため編集なし")
else:
    print("VAAPI:",x.text,"-> false")
    x.text="false"; x.attrib.pop("default",None)
    tmp=p.with_name("guisettings.display64.tmp")
    r.write(tmp,encoding="utf-8",xml_declaration=True)
    os.chmod(tmp,p.stat().st_mode&0o777); os.replace(tmp,p)
PY
if ! xfconf-query -c xfwm4 -p /general/use_compositing -s false; then cp -p "$T/guisettings.before.xml" "$G"; echo '設定変更失敗・復元'; exit 1; fi
echo "Xfceコンポジタ: $old -> false"
echo "バックアップ: $T"
echo '=== 作業64 完了 ==='
echo '修復版（全画面ではない方）を起動し、最初は最大化せず操作を確認。自動起動は無効のまま。'
echo '元Kodi・PVR・お気に入り・ネットワークは未変更。'
