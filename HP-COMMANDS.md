# HP COMMAND BOARD

更新：2026-12-03 / 作業15 — 元の視聴希望リストだけを再集約

作業14の全カタログ分析は取りやめます。既に実行している場合は Ctrl+C で停止し、プロンプトが戻ってから実行します。作業13が終わっている場合は停止操作は不要です。

今回はネット接続、配信検証、DB変更を行いません。元の watch-a.csv と watch-wanted.csv を保存したまま、希望局の初回優先リストと未掲載局を作成します。全カタログから無関係な局を新規追加しません。

FirefoxでF5を押して以下の1ブロックをコピーし、ターミナルで実行してください。

```bash
cd ~/.local/share/worldtv/WorldTV-1.2.0 &&
cat > /tmp/worldtv_rank15.py <<'PY'
import csv,re,collections,subprocess,sys,tempfile
from pathlib import Path

app=Path.cwd()
ops=app.parent/"ops"
out=Path.home()/"Desktop"/"World TV"
out.mkdir(exist_ok=True)
def read(p):
    with p.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
def write(p,header,rows):
    with p.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f)
        w.writerow(header)
        for row in rows:
            w.writerow([("'"+s if s.startswith(("=","+","-","@")) else s) for s in map(str,row)])
a=read(ops/"watch-a.csv")
w=read(ops/"watch-wanted.csv")
if len(a)!=2104 or len({r["公開局ID"] for r in a})!=1502:
    sys.exit("元のAリストの版が想定と異なります。停止します。")
pat=re.compile(r"\b(?:Disney|Cartoon Network|Nickelodeon|Nick Jr\.?|Nicktoons|TeenNick|Animax|MTV|Catfish|Dating|Jersey Shore|Teen Mom|Ridiculousness|The Hills|DAZN|Sky Sports?|TSN|Golf Channel|FUEL TV|Prima Sport|Digi Sport|Polsat Sport)\b",re.I)
major=re.compile(r"^(?:A&E|AMC|AXN|Animal Planet|BBC News|Bloomberg TV|Cartoon Network|CNN|CNBC|Comedy Central|Discovery Channel|Disney Channel|ESPN(?: [2-4])?|Eurosport [12]|Food Network|Fox News|Fox Sports|FX|Golf Channel|HBO|History|HGTV|MTV|National Geographic|Nickelodeon|Sky News|Sky Sports [12]|TLC|TNT|Warner TV|Animax Asia|Cinemax|DAZN [123]|FUEL TV|TSN4|Prima Sport 1|Digi Sport 1|Polsat Sport 1)$",re.I)
def norm(s): return " ".join(re.sub(r"[^\w]+"," ",s.casefold()).split())
def fast(r): return "pluto" in (r["サービス関連"]+" "+r["配信形態"]).casefold() or "fast" in r["配信形態"].casefold()
def explicit(r): return bool(pat.search(r["選局名"]+" "+r["ブランド"]))
def key(r):
    n=norm(r["選局名"]); c=r["局の国コード"]
    return ("FAST" if fast(r) else "brand" if r["ブランド"] or explicit(r) else c,n)
def rank(r):
    c=r["局の国コード"]; lang=r["言語"]
    return (0 if any(x in lang for x in ("jpn","eng","tgl","fil")) else 1, {"US":0,"JP":1,"PH":2,"GB":3,"AU":4,"CA":5,"ID":20}.get(c,10),1 if re.search(r"event|alternate|ppv",r["フィード名"],re.I) else 0,r["選局名"].casefold(),r["公開局ID"],r["公開フィードID"])
def cat(r):
    c=r["局の国コード"]
    if c=="JP": return "JP"
    if c=="PH": return "PH"
    if fast(r): return "FAST"
    if r["ブランド"] or explicit(r): return "Cable"
    if c=="US": return "US" if any(x in r["言語"] for x in ("eng","jpn","tgl","fil")) or not r["言語"] else "Other"
    if "eng" in r["言語"] or (c in ("GB","AU","CA") and not r["言語"]): return "English"
    return "Other"
g=collections.defaultdict(list)
for r in a: g[key(r)].append(r)
for k in g: g[k].sort(key=rank)
rep={k:v[0] for k,v in g.items()}
core=set()
missing=[]
for r in w:
    c=r["国コード"]; kind=r["局の種類"]; n=r["視聴希望局"]
    ids={x.strip().casefold() for x in r["公開局ID"].split("|") if x.strip()}
    corewanted=c in ("JP","PH") or (c in ("US","GB","AU","CA") and any(x in kind for x in ("公共","地上波","系列","主要ニュース")))
    extra=bool(pat.search(n+" "+kind))
    if not (corewanted or extra): continue
    matches=[k for k,rs in g.items() if any(x["局の国コード"]==c and (x["公開局ID"].casefold() in ids or norm(x["選局名"])==norm(n)) for x in rs)]
    if corewanted: core.update(matches)
    if not matches: missing.append((c,n,kind,r["公開局ID"],"元のAリストに同国一致なし"))
selected=sorted(core,key=lambda k:rank(rep[k]))
chosen=set(selected)
quotas={"US":25,"JP":10,"PH":8,"English":20,"Cable":52,"FAST":35}
for c,q in quotas.items():
    current=sum(cat(rep[k])==c for k in chosen)
    def order(k):
        r=rep[k]
        if c=="Cable": return (0 if major.search(r["選局名"]) else 1 if explicit(r) else 2,rank(r))
        if c=="FAST": return (0 if explicit(r) else 1,rank(r))
        return rank(r)
    for k in sorted(rep,key=order):
        if current>=q or len(selected)>=150: break
        if k not in chosen and cat(rep[k])==c:
            chosen.add(k); selected.append(k); current+=1
for k in sorted(rep,key=lambda k:rank(rep[k])):
    if len(selected)>=150: break
    if k not in chosen: chosen.add(k);selected.append(k)
base=len(selected)
for k in sorted(rep,key=lambda k:rank(rep[k])):
    if k not in chosen and any(explicit(r) for r in g[k]):
        chosen.add(k); selected.append(k)
# Exact HP matches only; preserve different country feeds as alternatives.
matches=collections.defaultdict(set)
for r in read(ops/"match/HP照合.csv"):
    if r["照合結果"]=="局ID・フィード一致" and r["HP配信ID"].isdecimal():
        matches[(r["公開局ID"].casefold(),r["公開フィードID"].casefold())].add(r["HP配信ID"])
with tempfile.TemporaryDirectory() as t:
    p=Path(t)/"fresh.csv"
    subprocess.run([sys.executable,"-m","worldtv","--db",str(app/"tv.sqlite3"),"export-csv",str(p)],check=True)
    local={r["stream_id"]:r for r in read(p)}
short=[]
alternates=[]
approved_ids=[]
seen_ids=set()
available=0
for i,k in enumerate(selected,1):
    r=rep[k]
    options=[]
    for x in g[k]:
        ids=matches.get((x["公開局ID"].casefold(),x["公開フィードID"].casefold()),set())
        for sid in sorted(ids,key=int):
            z=local.get(sid)
            if not z: continue
            state="review_required"
            if (z.get("rights_status"),z.get("contract_status"),z.get("safety_status"))==("confirmed","public","reviewed"):
                state="reviewed"
            elif z.get("rights_status") not in ("confirmed","unreviewed") or z.get("contract_status") not in ("public","unreviewed") or z.get("safety_status") not in ("reviewed","unreviewed"):
                state="restricted_or_avoid"
            if any(t in z.get("name","").casefold() for t in ("geo-blocked","geoblocked","geo blocked","subscription","pay-per-view","drm")): state="restricted_or_avoid"
            options.append((sid,x,state))
    if options: available+=1
    options.sort(key=lambda p:(0 if p[2]=="reviewed" else 1 if p[2]=="review_required" else 2,rank(p[1]),int(p[0])))
    first=options[0] if options else None
    short.append((i,"base" if i<=base else "explicit_add",cat(r),r["選局名"],r["局の国コード"],r["言語"],len(options),first[0] if first else "",first[2] if first else "no_exact_HP_match"))
    for sid,x,state in options:
        alternates.append((i,sid,x["局の国コード"],x["選局名"],x["公開フィードID"],state))
    for sid,x,state in options:
        if state=="reviewed" and sid not in seen_ids:
            approved_ids.append(sid);seen_ids.add(sid);break
write(out/"15 Priority shortlist.csv",["rank","tier","category","name","representative_country","language","HP_alternatives","first_id","review_state"],short)
write(out/"15 Exact HP alternatives.csv",["rank","stream_id","country","name","feed","review_state"],alternates)
write(out/"15 Missing wanted.csv",["country","name","type","station_id","reason"],missing)
(out/"15 Reviewed first-test IDs.txt").write_text("".join(s+"\n" for s in approved_ids),encoding="ascii")
print("=== 作業15 結果 ===")
print("元Aリスト:",len(a),"フィード /",len({r["公開局ID"] for r in a}),"局ID")
print("初回代表枠:",base,"後から指定された派生名の追加:",len(selected)-base,"合計:",len(selected))
print("分類:",dict(collections.Counter(cat(rep[k]) for k in selected)))
print("HP完全一致あり:",available,"一致なし:",len(selected)-available)
print("利用条件確認済み初回候補:",len(approved_ids))
print("元A内に同国一致なし（探索・地域版候補）:",len(missing))
print("優先局の先頭30:")
for row in short[:30]: print(row[0],ascii(row[3]),row[6],row[8])
print("=== 作業15 完了 ===")
PY
python3 -m py_compile /tmp/worldtv_rank15.py &&
python3 -u /tmp/worldtv_rank15.py
```

作業15の結果をフォームへ送ってください。デスクトップの World TV フォルダーに優先リスト、完全一致の配信代替、元A未掲載の希望局、利用条件確認済みの初回検証候補を保存します。

150枠のカテゴリ配分は暫定です。後から指定されたブランド・番組の派生名は全て追加枠に残します。同名地域版は初回の代表枠にまとめ、元Aリストと代替候補に保持します。地域制限や契約条件は希望順位と別管理です。視聴希望にあるが未掲載のものを削除しません。今回の処理では配信接続はゼロです。以後はこの固定リストの内側だけを検証します。
