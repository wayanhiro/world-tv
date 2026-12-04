#!/bin/bash
# 61: 時間制限なしで実再生と終了を確認。元Kodiは変更しない。
set -eu
umask 077
R="$HOME"
U="$(id -u)"
L="$R/.local/state/worldtv"
B="$R/.local/bin"
D="$R/Desktop"
if pgrep -u "$U" -x kodi.bin >/dev/null; then echo 'Kodi起動中。先に終了'; exit 1; fi
P="$(find "$L" -maxdepth 1 -type d -name 'restore59.*' -printf '%T@ %p\n' | sort -nr | head -1 | cut -d' ' -f2-)"
test -n "$P" && test -d "$P/home/.kodi/userdata" || { echo '作業59の試験環境なし。前回結果を確認する必要があります'; exit 1; }
echo '=== 作業61 作業59の保存状態 ==='
python3 - "$P/home/.kodi/userdata" "$R/.kodi/userdata" <<'PY'
import sqlite3,sys,re,xml.etree.ElementTree as ET
from pathlib import Path
def read(p,prefix,sql):
    ds=[x for x in (p/"Database").glob(prefix+"*.db") if re.fullmatch(prefix+r"\d+\.db",x.name)]
    if not ds: return []
    d=max(ds,key=lambda x:int(x.stem[len(prefix):]))
    with sqlite3.connect(d.resolve().as_uri()+"?mode=ro",uri=True,timeout=5) as c:
        return c.execute(sql).fetchall()
def fav(p):
    f=p/"favourites.xml"
    return len(ET.parse(f).getroot().findall("favourite")) if f.is_file() else 0
a,b=map(Path,sys.argv[1:])
q="select iUniqueId,sChannelName from channels where bIsRadio=0"
ca,cb=read(a,"TV",q),read(b,"TV",q)
enabled=read(a,"Addons","select enabled from installed where addonID='pvr.iptvsimple'")
print("TV登録:",len(ca),"/ 元:",len(cb),"局ID・名前一致:",len(set(ca)&set(cb)))
print("お気に入り:",fav(a),"/ 元:",fav(b))
print("PVR:",enabled)
print("キーマップ:",len(list((a/"keymaps").glob("*.xml"))))
if not ca or not cb or not set(cb)<=set(ca) or len(ca)<len(cb) or enabled!=[(1,)] or fav(a)<fav(b):
    raise SystemExit("復元不足のため起動中止")
PY
test -d "$D/World TV/33 Direct test" || { echo '試聴フォルダなし'; exit 1; }
if [ -n "$(find "$P/home" -type l -print -quit)" ]; then echo 'リンク検出。停止'; exit 1; fi
need="$(du -sk "$P/home" | cut -f1)"
free="$(df -Pk "$L" | awk 'END {print $4}')"
if [ "$free" -lt "$((need+1048576))" ]; then echo '空き容量不足'; exit 1; fi
T="$(mktemp -d "$L/play61.XXXXXX")"
H="$T/home"
cp -a "$P/home" "$H"
python3 - "$H/.kodi/userdata/sources.xml" "$D/World TV/33 Direct test" <<'PY'
from pathlib import Path
import sys,xml.etree.ElementTree as ET
p,d=map(Path,sys.argv[1:])
root=ET.parse(p).getroot() if p.exists() else ET.Element("sources")
v=root.find("video")
if v is None: v=ET.SubElement(root,"video")
if not any(x.text and x.text.rstrip("/") == str(d) for x in v.iter("path")):
    s=ET.SubElement(v,"source")
    ET.SubElement(s,"name").text="33 Direct test"
    ET.SubElement(s,"path",{"pathversion":"1"}).text=str(d)+"/"
    ET.SubElement(s,"allowsharing").text="false"
ET.ElementTree(root).write(p,encoding="utf-8",xml_declaration=True)
PY
A="${XAUTHORITY:-$R/.Xauthority}"
restore=0
if pgrep -u "$U" -x fcitx5 >/dev/null; then restore=1; fi
restore_input() {
    if [ "$restore" = 1 ] && ! pgrep -u "$U" -x fcitx5 >/dev/null; then fcitx5 -d >/dev/null 2>&1 || true; fi
}
trap restore_input EXIT
if [ "$restore" = 1 ]; then
    fcitx5-remote -e >/dev/null 2>&1 || true
    sleep 1
    pkill -TERM -u "$U" -x fcitx5 2>/dev/null || true
fi
echo '=== 作業61 実際の再生と終了（時間制限なし） ==='
echo "開始: $(date -Is)"
echo 'Ctrl+F8（または Videos > Files > 33 Direct test > 00 WATCH NOW）から既知の局を1つ再生。映像・音声を確認し、Xで停止、ホームのExitで終了。時間制限なし。Exit後15秒以上固まる場合は既存の緊急終了アイコンを使ってください。'
set +e
env -u LIBGL_ALWAYS_SOFTWARE HOME="$H" KODI_DATA="$H/.kodi" XDG_CONFIG_HOME="$H/.config" XDG_DATA_HOME="$H/.local/share" XDG_CACHE_HOME="$H/.cache" XAUTHORITY="$A" XMODIFIERS=@im=none kodi > "$T/console.txt" 2>&1
C=$?
set -e
echo "$C" > "$T/exit-code.txt"
echo "終了時刻: $(date -Is)"
echo "終了コード: $C"
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    echo '残存プロセスを停止'
    pkill -TERM -u "$U" -x kodi.bin || true
    sleep 4
    if pgrep -u "$U" -x kodi.bin >/dev/null; then pkill -KILL -u "$U" -x kodi.bin || true; sleep 2; fi
    echo '通常終了未確認。起動アイコン作成なし。'
    exit 1
fi
echo 'Kodi停止済み'
echo "試験保存先: $T"
if [ "$C" -ne 0 ]; then echo '通常終了未確認。起動アイコン作成なし。'; exit 1; fi
mkdir -p "$B"
printf '%s\n' "$H" > "$L/play61-profile.txt"
cat > "$B/worldtv-kodi-trial61" <<'START'
#!/bin/bash
set -eu
R="$HOME"
U="$(id -u)"
L="$R/.local/state/worldtv"
H="$(cat "$L/play61-profile.txt")"
case "$H" in "$L"/play61.*/home) ;; *) exit 1;; esac
test -d "$H/.kodi/userdata"
exec 9>"$L/trial61.lock"
flock -n 9 || exit 1
if pgrep -u "$U" -x kodi.bin >/dev/null; then exit 1; fi
A="${XAUTHORITY:-$R/.Xauthority}"
restore=0
if pgrep -u "$U" -x fcitx5 >/dev/null; then restore=1; fi
restore_input() {
    if [ "$restore" = 1 ] && ! pgrep -u "$U" -x fcitx5 >/dev/null; then fcitx5 -d >/dev/null 2>&1 || true; fi
}
trap restore_input EXIT
if [ "$restore" = 1 ]; then
    fcitx5-remote -e >/dev/null 2>&1 || true
    sleep 1
    pkill -TERM -u "$U" -x fcitx5 2>/dev/null || true
fi
args=()
if [ "${1:-}" = fullscreen ]; then args+=(--fullscreen); fi
env -u LIBGL_ALWAYS_SOFTWARE HOME="$H" KODI_DATA="$H/.kodi" XDG_CONFIG_HOME="$H/.config" XDG_DATA_HOME="$H/.local/share" XDG_CACHE_HOME="$H/.cache" XAUTHORITY="$A" XMODIFIERS=@im=none kodi "${args[@]}"
START
bash -n "$B/worldtv-kodi-trial61"
chmod 700 "$B/worldtv-kodi-trial61"
for mode in window fullscreen; do
    if [ "$mode" = fullscreen ]; then name='Kodi 修復版 全画面'; arg=fullscreen; else name='Kodi 修復版'; arg=; fi
    f="$D/worldtv-trial61-$mode.desktop"
    cat > "$f" <<EOF
[Desktop Entry]
Type=Application
Name=$name
Exec="$B/worldtv-kodi-trial61" $arg
Icon=kodi
Terminal=false
StartupNotify=false
EOF
    chmod +x "$f"
    gio set "$f" metadata::trusted true 2>/dev/null || true
done
echo '修復版起動アイコン2個作成（元アイコン・元Kodiは維持）'
echo '作業61 完了'
