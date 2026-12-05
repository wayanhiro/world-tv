#!/bin/bash
# 67: isolate favourite artwork requests without changing favourite actions.
set -eu
umask 077
L="$HOME/.local/state/worldtv"
H="$(cat "$L/play61-profile.txt")"
case "$H" in "$L"/play61.*/home) ;; *) echo '想定外のプロファイル'; exit 1;; esac
F="$H/.kodi/userdata/favourites.xml"
test -f "$F"
if pgrep -u "$(id -u)" -x kodi.bin >/dev/null; then
  echo 'Kodiを完全終了してから実行してください。固まっている場合は既存の緊急終了。'; exit 1
fi
T="$(mktemp -d "$L/fav67.XXXXXX")"
cp -p "$F" "$T/favourites.before.xml"
python3 - "$F" <<'PY'
from pathlib import Path
import sys, os, struct, zlib, xml.etree.ElementTree as ET
p=Path(sys.argv[1]); root=ET.parse(p); items=root.getroot().findall("favourite")
before=[(x.get("name"),x.text) for x in items]
target=[x for x in items if "http" in x.get("thumb","").lower()]
print("お気に入り:",len(items),"外部画像:",len(target))
if not items: raise SystemExit("お気に入りなし。変更中止")
if not target: raise SystemExit("外部画像は変更済みまたはなし。変更不要")
# A small neutral locally generated TV icon, no network request and no packages.
d=p.parent/"worldtv-local-art"; d.mkdir(exist_ok=True)
icon=d/"tv.png"
def chunk(k,b): return struct.pack(">I",len(b))+k+b+struct.pack(">I",zlib.crc32(k+b)&0xffffffff)
w,h=160,100
rows=[]
for y in range(h):
    row=bytearray()
    for x in range(w):
        c=(25,33,43)
        if 25<=x<135 and 15<=y<77: c=(70,147,177)
        if 31<=x<129 and 21<=y<71: c=(44,63,77)
        if 76<=x<84 and 77<=y<85 or 58<=x<102 and 85<=y<89: c=(70,147,177)
        row.extend(c)
    rows.append(b"\0"+row)
data=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2,0,0,0))+chunk(b"IDAT",zlib.compress(b"".join(rows)))+chunk(b"IEND",b"")
icon.write_bytes(data)
for x in target: x.set("thumb",str(icon))
assert before==[(x.get("name"),x.text) for x in items]
tmp=p.with_name("favourites.fav67.tmp")
root.write(tmp,encoding="utf-8",xml_declaration=True)
check=ET.parse(tmp).getroot().findall("favourite")
assert before==[(x.get("name"),x.text) for x in check]
os.chmod(tmp,p.stat().st_mode&0o777); os.replace(tmp,p)
print("局名・再生先・順序維持:",len(check),"ローカル画像へ変更:",len(target))
print("外部画像参照残り:",sum("http" in x.get("thumb","").lower() for x in check))
PY
echo "バックアップ: $T/favourites.before.xml"
echo '作業67 完了。Kodi 修復版を起動してお気に入りを操作してください。'
