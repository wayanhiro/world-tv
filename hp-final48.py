#!/usr/bin/env python3
"""Final local-only handoff; preserve existing Kodi profile and favourites."""
import csv,html,json,re,sqlite3,shutil,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from collections import Counter
from datetime import datetime
H=Path.home(); D=H/"Desktop/World TV"; O=H/".local/share/worldtv/ops"; U=H/".kodi/userdata"
base=Path((O/"finish47-latest.txt").read_text().strip())
src=D/"33 Direct test"/"47 WORLD TV"
if not src.is_dir(): raise SystemExit("作業47のフォルダなし")
run=Path(tempfile.mkdtemp(prefix="final48-",dir=D)); (O/"final48-latest.txt").write_text(str(run)+"\n")
def read(p):
    with p.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def save(p,head,rows):
    with p.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f); w.writerow(head); w.writerows(rows)
checks=read(base/"Kodi real player checks.csv")
good={r["name"] for r in checks if r["status"]=="player clock advanced; audio/video streams present"}
dest=D/"33 Direct test"/"00 WATCH NOW"; dest.mkdir(exist_ok=True)
copied=[]
for p in sorted(src.glob("*.strm")):
    name=re.sub(r"^\d+ ","",p.stem)
    if name in good:
        target=dest/p.name
        if not target.exists(): shutil.copy2(p,target)
        if target.read_bytes()==p.read_bytes(): copied.append((name,target))
# No PVR changes: optional playlist of the eight machine-checked files.
with (dest/"WATCH NOW.m3u").open("w",encoding="utf-8") as f:
    f.write("#EXTM3U\n")
    for n,p in copied: f.write("#EXTINF:-1,"+n+"\n"+p.read_text().strip()+"\n")
# Keep a private local copy of the actual favourites XML. Never upload it.
favorites=[]; p=U/"favourites.xml"
if p.is_file():
    if p.stat().st_size>4000000: print("お気に入りXMLが大きすぎるため解析省略")
    else:
        raw=p.read_bytes(); (run/"favourites-private.xml").write_bytes(raw)
        try:
            for x in ET.fromstring(raw).findall("favourite"):
                a=x.text or ""; n=x.get("name","")
                t="TV" if "pvr://channels/tv/" in a else "radio" if "pvr://channels/radio/" in a else "other"
                favorites.append([n,t])
        except ET.ParseError: print("お気に入りXML解析失敗。原本コピーは保存済み")
else: print("お気に入りXMLは現時点で未検出")
save(run/"Favorites names.csv",["name","type"],favorites)
# Read-only recent channel list (watch history is not proof of successful playback).
dbs=sorted((U/"Database").glob("TV[0-9]*.db"),key=lambda p:int(re.search(r"(\d+)\.db$",p.name).group(1)) if re.search(r"(\d+)\.db$",p.name) else 0,reverse=True)
recent=[]; group_rows=[]; channel_count=None
if dbs:
    try:
        con=sqlite3.connect(dbs[0].as_uri()+"?mode=ro",uri=True,timeout=8); con.execute("PRAGMA query_only=ON")
        def cols(t): return {r[1] for r in con.execute("PRAGMA table_info("+t+")")}
        cs=cols("channels")
        if {"bIsRadio","sChannelName"}<=cs:
            channel_count=con.execute("SELECT COUNT(*) FROM channels WHERE bIsRadio=0").fetchone()[0]
            if "iLastWatched" in cs:
                recent=con.execute("SELECT sChannelName,iLastWatched FROM channels WHERE bIsRadio=0 AND iLastWatched>0 ORDER BY iLastWatched DESC LIMIT 200").fetchall()
        if {"idGroup","sName"}<=cols("channelgroups") and "idGroup" in cols("map_channelgroups_channels"):
            group_rows=con.execute("SELECT g.sName,COUNT(m.idGroup) FROM channelgroups g LEFT JOIN map_channelgroups_channels m ON g.idGroup=m.idGroup GROUP BY g.idGroup ORDER BY g.sName").fetchall()
        con.close()
    except sqlite3.Error as e: print("TV DB読み取り注意:",type(e).__name__)
save(run/"Recently selected.csv",["name","Kodi last watched value"],recent)
save(run/"PVR groups.csv",["group","members"],group_rows)
# Link to the existing official-page launcher; keep its browser storage origin
# and path unchanged rather than replacing it with a new page.
portal=H/"Desktop"/"WORLD TV 47.html"
esc=html.escape
page='<!doctype html><meta charset="utf-8"><title>WORLD TV 朝の使い方</title><style>body{font:23px system-ui;background:#142332;color:#edf5ff;margin:30px;line-height:1.5}a{color:#b6e0ff}li{margin:8px}</style><h1>WORLD TV</h1><h2>すぐに試聴</h2><p>Kodi → Videos → Files → 33 Direct test → 00 WATCH NOW</p><p>機械判定成功の試聴候補 '+str(len(copied))+' 件。実際の映像・音・現在の配信条件は確認してください。</p><ul>'+''.join('<li>'+esc(n)+'</li>' for n,_ in copied)+'</ul><h2>今までのテレビ</h2><p>KodiのTVメニューは従来どおり。お気に入りも変更していません。</p>'
if portal.exists(): page+='<h2>公式視聴ページ</h2><p><a href="'+esc(portal.as_uri(),quote=True)+'">WORLD TV 47（星ボタン・検索）</a></p>'
page+='<h2>テレビ接続</h2><p>テレビ入力を切り替え、表示と音声を確認。音が出なければXfceの音量設定でHDMI/DisplayPortの出力を確認。接続後の実機確認が必要です。</p>'
(H/"Desktop"/"00 WORLD TV 朝の使い方.html").write_text(page,encoding="utf-8")
print("Kodi機械判定成功:",len(good),"即試聴フォルダ:",len(copied))
print("お気に入り総数:",len(favorites),"種類:",dict(Counter(t for _,t in favorites)))
print("お気に入り名（最大40件）:")
for n,t in favorites[:40]: print(" ",t," ".join(n.split())[:120])
print("既存TV登録数:",channel_count,"最近選局履歴:",len(recent),"PVRグループ:",len(group_rows))
print("既存設定、M3U、PVR、お気に入り原本は変更していません。")
print("保存先:",run)
print("=== 作業48 完了 ===")
