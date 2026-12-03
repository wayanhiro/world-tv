#!/usr/bin/env python3
"""Read-only inventory of Kodi channels and user-selected favourites."""
import csv,html,json,re,sqlite3,tempfile,unicodedata,xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict,Counter
H=Path.home(); D=H/"Desktop/World TV"; U=H/".kodi/userdata"; O=H/".local/share/worldtv/ops"
with (D/"15 Priority shortlist.csv").open(encoding="utf-8-sig",newline="") as f:
    wanted=list(csv.DictReader(f))
if len(wanted)!=226: raise SystemExit("固定希望リスト不一致")
run=Path(tempfile.mkdtemp(prefix="selection38-",dir=D))
(O/"selection38-latest.txt").write_text(str(run)+"\n",encoding="utf-8")
def norm(s):
    s=unicodedata.normalize("NFKC",str(s or "")).casefold()
    s=re.sub(r"\s*[\[(](?:\d{3,4}p|hd|sd|fhd|uhd|4k)[\])]\s*$","",s)
    s=re.sub(r"\s+(?:\d{3,4}p|hd|sd|fhd|uhd|4k)$","",s)
    return "".join(c for c in s if c.isalnum())
def clean(s):
    s=" ".join(str(s or "").split())
    return "'"+s if s.startswith(("=","+","-","@")) else s
def save(name,head,rows):
    with (run/name).open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f); w.writerow(head); w.writerows([[clean(v) if isinstance(v,str) else v for v in row] for row in rows])
# Do not open database for writing or change active Kodi settings.
dbs=sorted((U/"Database").glob("TV[0-9]*.db"),key=lambda p:int(re.search(r"(\d+)\.db$",p.name).group(1)) if re.search(r"(\d+)\.db$",p.name) else 0,reverse=True)
if not dbs: raise SystemExit("Kodi TV DBなし")
db=dbs[0]
con=sqlite3.connect(db.as_uri()+"?mode=ro",uri=True,timeout=8)
con.row_factory=sqlite3.Row
con.execute("PRAGMA query_only=ON")
def cols(t): return {r[1] for r in con.execute("PRAGMA table_info("+t+")")}
cs=cols("channels")
if not {"idChannel","sChannelName","bIsRadio"}<=cs: raise SystemExit("KodiのチャンネルDB形式が不明")
fields=["idChannel","sChannelName"]+[k for k in ("iUniqueId","iClientId","bIsHidden","iLastWatched") if k in cs]
channels=[dict(r) for r in con.execute("SELECT "+",".join(fields)+" FROM channels WHERE bIsRadio=0")]
groups=defaultdict(list)
if {"idChannel","idGroup"}<=cols("map_channelgroups_channels") and {"idGroup","sName"}<=cols("channelgroups"):
    for r in con.execute("SELECT m.idChannel,g.sName FROM map_channelgroups_channels m JOIN channelgroups g ON m.idGroup=g.idGroup"):
        if r[1] and r[1] not in groups[r[0]]: groups[r[0]].append(r[1])
con.close()
favorites=[]
p=U/"favourites.xml"
if p.is_file():
    root=ET.parse(p).getroot()
    for el in root.findall("favourite"):
        name=el.get("name",""); action=el.text or ""
        typ="TV" if "pvr://channels/tv/" in action else "radio" if "pvr://channels/radio/" in action else "other"
        # Keep only names and types in the export: no commands, URLs, thumbnails, or secrets.
        favorites.append((name,typ))
fnames={norm(n) for n,t in favorites if t=="TV"}
idx=defaultdict(list)
for r in wanted: idx[norm(r["name"])].append(r)
out=[]; hits=defaultdict(list)
for c in channels:
    n=c["sChannelName"]; matches=idx.get(norm(n),[])
    ranks=[str(r["rank"]) for r in matches]
    g=" | ".join(groups[c["idChannel"]])
    fav=norm(n) in fnames
    row=[c["idChannel"],n,g,",".join(ranks),int(fav),int(c.get("bIsHidden") or 0),c.get("iLastWatched") or 0]
    out.append(row)
    for r in matches: hits[str(r["rank"])].append(row)
out.sort(key=lambda r:(not bool(r[4]),not bool(r[3]),r[1].casefold(),r[0]))
save("Kodi channels.csv",["local_channel_id","name","groups","possible_wanted_ranks","favorite_name_match","hidden","last_watched"],out)
save("Kodi favorites.csv",["name","type"],favorites)
save("226 Kodi name matches.csv",["rank","wanted_name","possible_matches","matched_Kodi_names"],[(r["rank"],r["name"],len(hits[str(r["rank"])])," | ".join(dict.fromkeys(x[1] for x in hits[str(r["rank"])]))) for r in wanted])
# Local searchable index; no outgoing requests or embedded remote content.
esc=html.escape
data=json.dumps(out,ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
page='''<!doctype html><meta charset="utf-8"><title>Kodi channel finder</title>
<style>body{font:16px system-ui;margin:24px;background:#141c24;color:#e8eff5}input,select{padding:12px;font:inherit;margin:4px;background:#263747;color:white;border:1px solid #789}table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:10px;border-bottom:1px solid #425261}th{position:sticky;top:0;background:#263747}small{color:#b7c8da}button{padding:8px;margin:4px}a{color:white}</style>
<h1>Kodi 選局リスト</h1><p>既存TVの登録局名を検索するための一覧です。再生可否・放送権・同一局や地域フィードは未確認です。お気に入りはKodiで登録してください。このページから配信への接続は行いません。</p>
<input id="q" placeholder="ABC, MTV, TBS など"><select id="f"><option value="all">全登録局</option><option value="wanted">希望226枠との名前一致</option><option value="fav">お気に入りとの名前一致</option></select><span id="count"></span><div><button id="prev">前へ</button><button id="next">次へ</button></div><table><thead><tr><th>局名</th><th>グループ</th><th>希望枠</th><th>お気に入り</th></tr></thead><tbody id="rows"></tbody></table>
<script>const DATA=__DATA__;let page=0;const q=document.getElementById("q"),f=document.getElementById("f");function draw(){let s=q.value.toLowerCase().trim(),a=DATA.filter(r=>(!s||(r[1]+" "+r[2]).toLowerCase().includes(s))&&(f.value==="all"||(f.value==="wanted"&&r[3])||(f.value==="fav"&&r[4])));page=Math.max(0,Math.min(page,Math.ceil(a.length/100)-1));document.getElementById("count").textContent=a.length+" 件 / "+(page+1)+" ページ";let body=document.getElementById("rows");body.replaceChildren();for(let r of a.slice(page*100,page*100+100)){let tr=document.createElement("tr");for(let v of [r[1],r[2],r[3],r[4]?"★":""]){let td=document.createElement("td");td.textContent=v;tr.appendChild(td)}body.appendChild(tr)}}q.oninput=f.onchange=()=>{page=0;draw()};document.getElementById("prev").onclick=()=>{page--;draw()};document.getElementById("next").onclick=()=>{page++;draw()};draw();</script>'''.replace("__DATA__",data)
(run/"Channel finder.html").write_text(page,encoding="utf-8")
# Existing trial folder remains unchanged.
print("Kodi TV DB:",db.name)
print("既存TV登録数:",len(channels))
print("名前一致の希望枠:",len(hits),"/",len(wanted))
print("お気に入り総数:",len(favorites),"TV:",sum(t=="TV" for _,t in favorites))
print("TVお気に入り局名（最大50件）:")
for n,t in [x for x in favorites if x[1]=="TV"][:50]: print(" ",clean(n))
print("希望リスト先頭30枠の候補数:")
for r in wanted[:30]: print(r["rank"],clean(r["name"]),len(hits[str(r["rank"])]))
print("保存先:",run)
print("=== 作業38 完了 ===")
