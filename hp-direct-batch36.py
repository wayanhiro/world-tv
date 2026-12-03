#!/usr/bin/env python3
"""Fixed-list discovery, guarded decode and separate trial files; no PVR mutation."""
import ast,csv,json,re,sqlite3,subprocess,sys,tempfile,time,unicodedata,ipaddress
from collections import Counter,defaultdict
from pathlib import Path
from urllib.parse import urlsplit
H=Path.home(); A=H/".local/share/worldtv/WorldTV-1.2.0"; O=A.parent/"ops"; D=H/"Desktop/World TV"
def read(p):
    with p.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def norm(s): return "".join(c for c in unicodedata.normalize("NFKC",str(s or "")).casefold() if c.isalnum())
def cc(s):
    s=str(s or "").upper().strip()
    return "GB" if s=="UK" else s
wanted=read(D/"15 Priority shortlist.csv")
if len(wanted)!=226: raise SystemExit("固定226枠が見つかりません。")
R={str(r["rank"]):r for r in wanted}
subprocess.run([sys.executable,"-m","worldtv","preflight"],cwd=A,check=True)
run=Path(tempfile.mkdtemp(prefix="direct36-",dir=D)); (O/"direct36-latest.txt").write_text(str(run)+"\n")
trial=run/"Kodi trial"; trial.mkdir()
def download(url,p,limit=25000000):
    return subprocess.run(["curl","--proto","=https","--fail","--silent","--show-error","--connect-timeout","10","--max-time","65","--max-filesize",str(limit),url,"-o",str(p)]).returncode==0
def host(url):
    try: return urlsplit(url).hostname or ""
    except ValueError: return ""
def is_suffix(h,d): return bool(d) and (h==d or h.endswith("."+d))
def valid(u):
    try:
        v=urlsplit(u)
        if v.scheme!="https" or not v.hostname or v.netloc!=v.hostname or v.query or v.fragment or not v.path.lower().endswith(".m3u8"): return False
        try: ipaddress.ip_address(v.hostname); return False
        except ValueError: return "." in v.hostname
    except ValueError: return False
def same_site(h,website):
    w=host(website); w=w[4:] if w.startswith("www.") else w
    # Do not infer ownership from generic shared hosting or social platforms.
    generic=("youtube.com","facebook.com","instagram.com","x.com","twitter.com","blogspot.com","github.io","wordpress.com","cloudfront.net","akamaized.net","wurl.com","amagi.tv","vimeo.com","twitch.tv","linktr.ee","weebly.com","wixsite.com")
    return w and not any(is_suffix(w,x) for x in generic) and is_suffix(h,w)
def parse_m3u(p):
    tag=None
    for l in p.read_text(errors="replace").splitlines():
        l=l.strip()
        if l.startswith("#EXTINF"): tag=l
        elif l and not l.startswith("#"):
            if tag: yield tag,l
            tag=None
def csvsave(p,head,rows):
    with p.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f); w.writerow(head); w.writerows(rows)
# Keep the successful prior local trials and their original provenance.
seed={}
try:
    prev=Path((O/"direct35-latest.txt").read_text().strip())
    by_title={tag.rsplit(",",1)[-1]:u for tag,u in parse_m3u(prev/"candidates.m3u")}
    by_sid={r["stream_id"]:by_title.get(r["name"]) for r in read(prev/"map.csv")}
    for r in read(prev/"results.csv"):
        u=by_sid.get(r["stream_id"])
        if r["technical_status"]=="success" and u and valid(u): seed[u]=r["name"]
except (OSError,KeyError,ValueError) as e: print("旧試験引継ぎ注意:",e,flush=True)
print("引継ぎ成功URL:",len(seed),flush=True)
# Exact station/feed mapping from the fixed HP shortlist, not substring brand matching.
idmap=defaultdict(set)
try:
    alts=read(D/"15 Exact HP alternatives.csv")
    ids=defaultdict(set)
    for r in alts: ids[r["stream_id"]].add(str(r["rank"]))
    files=list(O.rglob("HP照合_全A.csv"))+list(O.rglob("HP照合.csv"))
    for p in files:
        for r in read(p):
            if r.get("照合結果")!="局ID・フィード一致": continue
            for rank in ids.get(r.get("HP配信ID"),()):
                ch=(r.get("公開局ID") or "").strip()
                feed=(r.get("公開フィードID") or "").strip()
                if ch: idmap[(ch.casefold(),feed.casefold())].add(rank)
except (OSError,KeyError) as e: print("既存照合表注意:",e,flush=True)
print("既存局・フィード対応:",len(idmap),flush=True)
# Reuse previous explicit owner/CDN station rules without executing the old script.
oldrules=defaultdict(set)
oldpath=Path("/tmp/hp-direct-batch35.py")
if oldpath.is_file():
    try:
        for n in ast.parse(oldpath.read_text()).body:
            if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="rules" for t in n.targets):
                for country,name,ident,hosts in ast.literal_eval(n.value):
                    oldrules[ident.casefold()].update(hosts)
    except (OSError,ValueError,SyntaxError): pass
# Additional specific broadcaster-associated CDN names, not generic CDN suffixes.
extra={
"gbnews.uk":("live-gbnews.simplestreamcdn.com",),
"nhkworldjapan.jp":("hls.nhkworld.jp",),
"dwenglish.de":("dwamdstream102.akamaized.net",),
"deutschewelleenglish.de":("dwamdstream102.akamaized.net",),
"france24english.fr":("live.france24.com",),
}
for i,hs in extra.items(): oldrules[i].update(hs)
# Fetch metadata and stream index once. The catalog is an index, not proof of permission.
data={}
for name in ("channels","feeds","streams"):
    p=run/(name+".json")
    if download("https://iptv-org.github.io/api/"+name+".json",p):
        try:
            v=json.loads(p.read_text())
            if isinstance(v,list): data[name]=v
        except (ValueError,OSError): pass
    print("公開索引",name,len(data.get(name,[])),flush=True)
channels={str(c.get("id","")).casefold():c for c in data.get("channels",[]) if isinstance(c,dict)}
feeds={(str(f.get("channel","")).casefold(),str(f.get("id","")).casefold()):f for f in data.get("feeds",[]) if isinstance(f,dict)}
nameindex=defaultdict(set)
for rank,r in R.items():
    nameindex[(cc(r.get("representative_country")),norm(r.get("name")))].add(rank)
for cid,c in channels.items():
    names=[c.get("name","")]+(c.get("alt_names") or [])
    for n in names:
        # Exact station name and country, main feed only as a fallback.
        for rank in nameindex.get((cc(c.get("country")),norm(n)),()):
            idmap[(cid,"")].add(rank)
rows=[]; found=Counter(); eligible=Counter(); reasons=Counter()
# Known public direct stations in previous tests remain related candidates
# unless a fixed-list rank can be established exactly.
def rank_for_name(name):
    matches=[rank for rank,r in R.items() if norm(r["name"])==norm(name)]
    return matches[0] if len(matches)==1 else ""
for u,n in seed.items():
    rows.append((rank_for_name(n),n,u,"previous decode success","",True))
for s in data.get("streams",[]):
    if not isinstance(s,dict): continue
    cid=str(s.get("channel") or "").casefold(); fid=str(s.get("feed") or "").casefold()
    c=channels.get(cid,{})
    f=feeds.get((cid,fid),{})
    exact=idmap.get((cid,fid),set()) if fid else set()
    fallback=idmap.get((cid,""),set()) if (not fid or f.get("is_main") is True or fid in ("sd","hd","uhd")) else set()
    ranks=exact or fallback
    if not ranks: continue
    u=str(s.get("url") or ""); h=host(u)
    labels=" ".join(str(x) for x in (s.get("labels") or []))+" "+str(s.get("title") or "")
    for rank in sorted(ranks,key=int):
        found[rank]+=1
        reason=""
        if re.search(r"geo.?block|subscription|pay.per.view|drm|login required|paid",labels,re.I): reason="known_restriction"
        elif s.get("referrer") or s.get("user_agent"): reason="custom_headers_required"
        elif not valid(u): reason="url_review"
        elif c.get("is_nsfw"): reason="excluded_content"
        else:
            own=same_site(h,c.get("website") or "")
            known=any(is_suffix(h,x) for x in oldrules.get(cid,()))
            # FAST platform delivery only if feed metadata expressly includes Japan
            # or worldwide. Never use a region override or emulate client headers.
            area=f.get("broadcast_area") or []
            if isinstance(area,str): area=[area]
            worldwide=any(str(x).upper() in ("C/JP","R/INT","R/WORLD","JP") for x in area)
            platform=worldwide and any(is_suffix(h,x) for x in ("pluto.tv","plex.tv","samsungtvplus.com","rakuten.tv"))
            if not (own or known or platform): reason="source_review"
            else:
                eligible[rank]+=1
                n=R[rank]["name"]
                evidence="catalog website match" if own else "known station CDN" if known else "Japan/worldwide FAST metadata"
                rows.append((rank,n,u,evidence,cid,False))
        if reason: reasons[(rank,reason)]+=1
# Retain official catalog metadata and non-eligible counts; do not contact relays.
csvsave(run/"226 discovery.csv",["rank","name","index_candidates","eligible","source_review","known_restriction","custom_headers_required","url_review"],
    [(k,r["name"],found[k],eligible[k],reasons[(k,"source_review")],reasons[(k,"known_restriction")],reasons[(k,"custom_headers_required")],reasons[(k,"url_review")]) for k,r in R.items()])
# Deduplicate URL, then distribute by rank before testing alternatives.
by=defaultdict(list); seen=set()
for row in rows:
    rank,n,u,e,cid,old=row
    if u in seen: continue
    seen.add(u); by[rank or "related:"+n].append(row)
keys=sorted(by,key=lambda k:(0,int(k)) if k.isdigit() else (1,k))
ordered=[by[k][j] for j in range(4) for k in keys if len(by[k])>j][:180]
print("固定枠で索引候補あり:",sum(v>0 for v in found.values()),"試験候補:",len(ordered),"旧成功:",sum(x[-1] for x in ordered),flush=True)
# Preserve local trial files and one M3U of technical successes. NOT the regular PVR list.
successes={}
def publish(row):
    rank,n,u,e,cid,old=row
    key=rank or "related:"+n
    if key not in successes: successes[key]=row
    # Use stable rank-prefixed file names and a separate directory.
    fname=re.sub(r'[\\/:*?"<>|\r\n]','_',((rank+" ") if rank else "")+n)[:100]+".strm"
    p=trial/fname
    if not p.exists(): p.write_text(u+"\n",encoding="utf-8")
    m=trial/"Technical trial.m3u"
    tmp=m.with_suffix(".tmp")
    tmp.write_text("#EXTM3U\n"+"".join("#EXTINF:-1,"+r[1].replace("\n"," ")+"\n"+r[2]+"\n" for r in successes.values()),encoding="utf-8")
    tmp.replace(m)
for row in ordered:
    if row[-1]: publish(row)
# Previously verified streams need no identical repeat. New URLs use guarded probe.
todo=[r for r in ordered if not r[-1]]
db=run/"trial.sqlite3"; lookup={}
if todo:
    m=run/"candidates.m3u"
    with m.open("w",encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for j,row in enumerate(todo,1):
            t=f"WT36_{j:03d}"; lookup[t]=row
            f.write(f'#EXTINF:-1 tvg-id="{t}",{t}\n{row[2]}\n')
def cli(*a,**kw): return subprocess.run([sys.executable,"-m","worldtv","--db",str(db),*a],cwd=A,**kw)
ids={}
if todo:
    cli("import-m3u",str(m),"--source","public-catalog-candidate",check=True)
    cli("export-csv",str(run/"map.csv"),check=True)
    for r in read(run/"map.csv"):
        if r["name"] in lookup: ids[r["name"]]=r["stream_id"]
    if len(ids)!=len(lookup): raise SystemExit("試験DB照合不一致。通信開始なし。")
total=Counter(); families=Counter(); consecutive=0; started=time.monotonic()
with (run/"results.csv").open("w",encoding="utf-8",newline="") as fp:
    w=csv.writer(fp); w.writerow(["rank","name","source_evidence","host","status","scope"])
    for row in ordered:
        if row[-1]:
            w.writerow([row[0],row[1],row[3],host(row[2]),"previous_success","fixed" if row[0] else "related"]); total["previous_success"]+=1
    fp.flush()
    for j,(t,row) in enumerate(lookup.items(),1):
        if time.monotonic()-started>180*60 or consecutive>=10:
            print("時間または連続失敗による安全停止",flush=True); break
        rank,n,u,e,cid,old=row; h=host(u)
        if families[h]>=3:
            status="skipped_host_failures"
        else:
            sid=ids[t]
            print(f"[{j}/{len(todo)}] {rank or '関連'} {n}",flush=True)
            try:
                cli("probe","--retry","--stream-id",str(sid),"--limit","1","--confirm-isolation",timeout=65,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                with sqlite3.connect(db) as con:
                    z=con.execute("SELECT status FROM checks WHERE stream_id=? ORDER BY rowid DESC LIMIT 1",(sid,)).fetchone()
                status=str(z[0]) if z else "no_result"
            except subprocess.TimeoutExpired: status="timeout"
            if status=="success":
                publish(row); consecutive=0; families[h]=0
            else:
                consecutive+=1; families[h]+=1
            time.sleep(3)
        total[status]+=1; w.writerow([rank,n,e,h,status,"fixed" if rank else "related"]); fp.flush()
        print("  結果:",status,flush=True)
print("結果集計:",dict(total),flush=True)
print("固定希望枠の技術成功:",sum(k.isdigit() for k in successes),flush=True)
print("試聴ファイル作成局:",len(successes),flush=True)
print("成功局:",", ".join(r[1] for r in successes.values()),flush=True)
print("保存先:",run,flush=True)
print("=== 作業36 完了 ===",flush=True)
