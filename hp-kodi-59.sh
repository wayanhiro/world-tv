#!/bin/bash
# 作業59: 短い実行入口。作業58の再出力は不要。
set -eu
umask 077
R="$HOME"
U="$(id -u)"
L="$R/.local/state/worldtv"
P="$L/pvr57.yR6VBP"
test -d "$P/home/.kodi" || { echo '作業57の環境なし'; exit 1; }
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    echo 'Kodiが起動中です。終了後に実行してください。'
    exit 1
fi
echo '=== 作業59 登録状態と設定差分 ==='
python3 - "$P/home/.kodi/userdata" "$R/.kodi/userdata" <<'PY'
import re,sys,sqlite3,xml.etree.ElementTree as ET
from pathlib import Path
def db(p,prefix):
    ds=[x for x in (p/"Database").glob(prefix+"*.db") if re.fullmatch(prefix+r"\d+\.db",x.name)]
    return max(ds,key=lambda x:int(x.stem[len(prefix):])) if ds else None
def query(p,prefix,sql):
    f=db(p,prefix)
    if not f: return []
    with sqlite3.connect(f.resolve().as_uri()+"?mode=ro",uri=True,timeout=5) as c:
        return c.execute(sql).fetchall()
def channels(p):
    return query(p,"TV","select iUniqueId,sChannelName from channels where bIsRadio=0")
def addons(p):
    return {r[0] for r in query(p,"Addons","select addonID from installed where enabled=1")}
def settings(p):
    f=p/"guisettings.xml"
    if not f.exists(): return {}
    root=ET.parse(f).getroot()
    return {x.get("id"):x.text for x in root.iter("setting") if x.get("id")}
a,b=map(Path,sys.argv[1:])
ca,cb=channels(a),channels(b)
aa,ab=addons(a),addons(b)
print("作業57 TV登録数:",len(ca),"本番TV登録数:",len(cb))
print("局ID・名前の一致:",len(set(ca)&set(cb)),"/ 本番の一意な組:",len(set(cb)))
print("作業57 PVR有効:", "pvr.iptvsimple" in aa)
print("本番のみ有効なアドオン:",", ".join(sorted(ab-aa)))
sa,sb=settings(a),settings(b)
print("異なるGUI設定ID（値なし）:",", ".join(sorted(k for k in sa.keys()|sb.keys() if sa.get(k)!=sb.get(k))))
# URL・認証設定・ログ原文は表示しない
if "pvr.iptvsimple" not in aa or not ca or len(ca)<len(cb) or not set(cb)<=set(ca):
    print("復元が未完了。作業57のコピーを起動せず停止します。")
    sys.exit(3)
PY
echo '=== 作業59 操作用設定の追加試験 ==='
if [ -n "$(find "$P/home" -type l -print -quit)" ]; then
    echo 'シンボリックリンク検出。試験中止。'; exit 1
fi
need="$(du -sk "$P/home" | cut -f1)"
free="$(df -Pk "$L" | awk 'END {print $4}')"
if [ "$free" -lt "$((need+1048576))" ]; then echo '空き容量不足'; exit 1; fi
T="$(mktemp -d "$L/restore59.XXXXXX")"
H="$T/home"
cp -a "$P/home" "$H"
for f in favourites.xml keymaps; do
    if [ -e "$R/.kodi/userdata/$f" ]; then
        cp -a "$R/.kodi/userdata/$f" "$H/.kodi/userdata/"
    fi
done
if [ -n "$(find "$H" -type l -print -quit)" ]; then echo 'リンク検出。停止。'; exit 1; fi
A="${XAUTHORITY:-$R/.Xauthority}"
restore=0
if pgrep -u "$U" -x fcitx5 >/dev/null; then restore=1; fi
restore_input() {
    if [ "$restore" = 1 ] && ! pgrep -u "$U" -x fcitx5 >/dev/null; then
        fcitx5 -d >/dev/null 2>&1 || true
    fi
}
trap restore_input EXIT
if [ "$restore" = 1 ]; then
    fcitx5-remote -e >/dev/null 2>&1 || true
    sleep 1
    pkill -TERM -u "$U" -x fcitx5 2>/dev/null || true
fi
echo 'TV一覧・お気に入りを確認し、Exitで終了。再生はまだ不要。'
set +e
timeout -k 8s 180s env -u LIBGL_ALWAYS_SOFTWARE HOME="$H" KODI_DATA="$H/.kodi" XDG_CONFIG_HOME="$H/.config" XDG_DATA_HOME="$H/.local/share" XDG_CACHE_HOME="$H/.cache" XAUTHORITY="$A" XMODIFIERS=@im=none kodi > "$T/console.txt" 2>&1
C=$?
set -e
echo "終了コード: $C"
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    pkill -TERM -u "$U" -x kodi.bin || true
    sleep 4
    if pgrep -u "$U" -x kodi.bin >/dev/null; then pkill -KILL -u "$U" -x kodi.bin || true; sleep 2; fi
fi
pgrep -u "$U" -x kodi.bin || echo 'Kodi停止済み'
echo "試験保存先: $T"
echo '作業59 完了'
