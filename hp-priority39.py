#!/usr/bin/env python3
"""Local priority browsing aid. No network playback or Kodi writes."""
import csv,html,re,sqlite3,unicodedata
from collections import defaultdict
from pathlib import Path
H=Path.home(); D=H/"Desktop/World TV"; O=H/".local/share/worldtv/ops"
src=Path((O/"selection38-latest.txt").read_text().strip())
def read(p):
    with p.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def norm(s):
    s=unicodedata.normalize("NFKC",str(s or "")).casefold()
    s=re.sub(r"\s*[\[(](?:\d{3,4}p|hd|sd|fhd|uhd|4k)[\])]\s*$","",s)
    s=re.sub(r"\s+(?:\d{3,4}p|hd|sd|fhd|uhd|4k)$","",s)
    return "".join(c for c in s if c.isalnum())
wanted=read(D/"15 Priority shortlist.csv")
if len(wanted)!=226: raise SystemExit("固定226枠不一致")
channels=read(src/"Kodi channels.csv")
aliases=defaultdict(set)
for a in read(D/"15 Exact HP alternatives.csv"):
    n=a.get("name","")
    if n: aliases[a["rank"]].add(norm(n))
index=defaultdict(list)
for c in channels:
    if str(c.get("hidden","0"))!="1": index[norm(c["name"])].append(c)
rows=[]; counts={}
for r in wanted:
    rank=r["rank"]; seen=set(); candidates=[]
    keys={norm(r["name"])} | aliases[rank]
    for k in keys:
        for c in index.get(k,[]):
            if c["local_channel_id"] in seen: continue
            seen.add(c["local_channel_id"]); candidates.append(c)
    candidates.sort(key=lambda c:(norm(c["name"])!=norm(r["name"]),c["name"].casefold()))
    counts[rank]=len(candidates)
    for c in candidates:
        rows.append((rank,r["name"],r.get("representative_country",""),c["name"],c["groups"],"name" if norm(c["name"])==norm(r["name"]) else "prior candidate alias"))
def clean(s):
    s=" ".join(str(s).split())
    return "'"+s if s.startswith(("=","+","-","@")) else s
with (src/"Priority 39.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["rank","wanted","country","Kodi name","group","match"]); w.writerows([[clean(s) for s in row] for row in rows])
from json import dumps
data=dumps(rows,ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
page='''<!doctype html><meta charset="utf-8"><title>World TV priority selection</title><style>body{font:17px system-ui;color:#e7eff7;background:#15202b;margin:24px}input{padding:12px;background:#263746;color:white;font:inherit;width:60%}table{width:100%;border-collapse:collapse}td,th{padding:10px;text-align:left;border-bottom:1px solid #536372}th{position:sticky;top:0;background:#263746}button{padding:8px;font:inherit}small{color:#b9c8d6}</style><h1>World TV 希望局の選局ガイド</h1><p>既存Kodiの名前とグループを表示します。候補の同一性・配信権・視聴可否は未確認です。利用条件が確認できる放送をKodiで選び、気に入った局はCキーのコンテキストメニューからお気に入りに追加します。</p><input id="q" placeholder="局名、国、グループ、順位で検索"><span id="count"></span><table><thead><tr><th>順位・希望局</th><th>Kodiで探す名前</th><th>グループ</th></tr></thead><tbody id="body"></tbody></table><script>const DATA=__DATA__;function draw(){const q=document.getElementById("q").value.toLowerCase().trim();const a=DATA.filter(r=>r.join(" ").toLowerCase().includes(q));document.getElementById("count").textContent=a.length+" 候補";const b=document.getElementById("body");b.replaceChildren();for(const r of a){const tr=document.createElement("tr");for(const v of [r[0]+" "+r[1]+" ("+r[2]+")",r[3],r[4]]){const td=document.createElement("td");td.textContent=v;tr.appendChild(td)}b.appendChild(tr)}}document.getElementById("q").oninput=draw;draw()</script>'''.replace("__DATA__",data)
p=src/"Priority 39.html";p.write_text(page,encoding="utf-8")
print("実際の完全名前一致枠:",sum(bool(r["possible_wanted_ranks"]) for r in channels),"登録行（重複含む）")
print("候補がある希望枠:",sum(v>0 for v in counts.values()),"/ 226")
print("照合候補行:",len(rows))
print("先頭30枠（別名を含む）:")
for r in wanted[:30]: print(r["rank"],r["name"],counts[r["rank"]])
print("選局ガイド:",p)
print("=== 作業39 完了 ===")
