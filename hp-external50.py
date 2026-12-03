#!/usr/bin/env python3
"""External-source delta discovery. Local baseline, public metadata, guarded trials.
No active PVR edits, no credentials, no access-control or regional bypass."""
import csv,html,json,re,sqlite3,subprocess,sys,tempfile,time,unicodedata,ipaddress,fcntl,socket,xml.etree.ElementTree as ET
from pathlib import Path
from collections import defaultdict,Counter
from urllib.parse import urlsplit,parse_qsl,unquote
H=Path.home(); A=H/".local/share/worldtv/WorldTV-1.2.0"; O=A.parent/"ops"; D=H/"Desktop/World TV"; U=H/".kodi/userdata"
lock=(O/"external50.lock").open("a")
try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError: raise SystemExit("作業50は既に動作中")
subprocess.run([sys.executable,"-m","worldtv","preflight"],cwd=A,check=True)
run=Path(tempfile.mkdtemp(prefix="external50-",dir=D)); (O/"external50-latest.txt").write_text(str(run)+"\n")
deadline=time.monotonic()+5*3600
def log(*a): print(time.strftime("%H:%M:%S"),*a,flush=True)
def read(p):
    with p.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def save(p,head,rows):
    with p.open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f); w.writerow(head); w.writerows(rows)
def pointer(n): return Path((O/(n+"-latest.txt")).read_text().strip())
def norm(s): return "".join(c for c in unicodedata.normalize("NFKC",str(s or "")).casefold() if c.isalnum())
def namekey(s):
    s=re.sub(r"\s*[\[(](?:\d{3,4}p|hd|sd|fhd|uhd|4k)[\])]\s*$","",str(s or ""),flags=re.I)
    return norm(s)
def country(s):
    s=str(s or "").strip().upper()
    return {"UK":"GB","USA":"US","UNITED STATES":"US","UNITED KINGDOM":"GB","JAPAN":"JP","AUSTRALIA":"AU","CANADA":"CA","PHILIPPINES":"PH"}.get(s,s)
def host(u):
    try: return urlsplit(u).hostname or ""
    except ValueError: return ""
def suff(h,d): return h==d or h.endswith("."+d)
def cli(db,*args,**kw): return subprocess.run([sys.executable,"-m","worldtv","--db",str(db),*args],cwd=A,**kw)
def attr(line,key):
    m=re.search(r'(?:^|\s)'+re.escape(key)+r'\s*=\s*"([^"]*)"',line,re.I); return m.group(1) if m else ""
def parse_m3u(p):
    if not p.is_file() or p.stat().st_size>35000000: return []
    out=[]; row=None
    for line in p.read_text(encoding="utf-8-sig",errors="replace").splitlines():
        line=line.strip()
        if line.startswith("#EXTINF:"):
            # split at first comma outside quotes
            split=re.split(r',(?=(?:[^"]*"[^"]*")*[^"]*$)',line,maxsplit=1)
            name=(split[1] if len(split)>1 else attr(line,"tvg-name")).strip()
            row={"name":name,"id":attr(line,"tvg-id"),"group":attr(line,"group-title"),"country":attr(line,"tvg-country"),"lang":attr(line,"tvg-language"),"flags":line,"special":False}
        elif row and line.startswith(("#EXTVLCOPT:","#KODIPROP:","#EXTHTTP:")): row["special"]=True
        elif row and line and not line.startswith("#"):
            if line.startswith(("http://","https://")): out.append(dict(row,url=line))
            row=None
    return out
# Baseline: original Phase1/installed database, AND the actual cached/local
# playlist used by Kodi if discoverable. Never fetch a private configured URL.
old_csv=run/"Original database.csv"
cli(A/"tv.sqlite3","export-csv",str(old_csv),check=True)
original=read(old_csv)
baseline={str(r.get("url") or r.get("stream_url") or "").strip() for r in original}; baseline.discard("")
old_ids={str(r.get("channel_id") or "").casefold() for r in original}; old_ids.discard("")
old_names={namekey(r.get("name")) for r in original}; old_names.discard("")
old_url_count=len(baseline)
cache_roots=[U/"addon_data"/"pvr.iptvsimple"]
paths=set()
for root in cache_roots:
    if not root.is_dir(): continue
    for p in root.rglob("*"):
        if not p.is_file(): continue
        if p.suffix.lower() in (".m3u",".m3u8"): paths.add(p)
        if p.suffix.lower()==".xml" and "settings" in p.name:
            try:
                for x in ET.parse(p).getroot().iter("setting"):
                    if (x.get("id") or "").lower() not in ("m3upath","m3uurl"): continue
                    v=(x.text or x.get("value") or "").strip()
                    if v.startswith("special://userdata/"): v=str(U/v.removeprefix("special://userdata/"))
                    if v.startswith("file://"): v=unquote(urlsplit(v).path)
                    if v.startswith("/"): 
                        q=Path(v)
                        if q.is_file() and q.suffix.lower() in (".m3u",".m3u8"): paths.add(q)
            except (OSError,ET.ParseError): pass
# A full original local playlist may be in the original project directory.
for p in (H/"Desktop/WorldTV-Phase1").glob("*.m3u*"): paths.add(p)
actual=[]
for p in sorted(paths):
    try:
        r=parse_m3u(p)
        if len(r)>=10000: actual.append((len(r),p,r))
    except OSError: pass
if actual:
    # Union only large original/cache sources; not newly made trial playlists.
    for _,p,rows in actual:
        baseline.update(r["url"] for r in rows)
        old_ids.update(r["id"].casefold() for r in rows if r["id"])
        old_names.update(namekey(r["name"]) for r in rows)
    baseline_note="original DB + large Kodi cache/local M3U; exact active coverage still not guaranteed"
else: baseline_note="original DB only; actual Kodi 11462-entry M3U not located"
log("元DB行数",len(original),"元DB一意URL",old_url_count,"大規模ローカルM3U",len(actual),"比較URL合計",len(baseline))
log("比較範囲:",baseline_note)
# Exact equality is deliberately not a fuzzy URL comparison. Also record
# normalized station ID and name leads, never assert identity from name alone.
def difference(r):
    if r["url"] in baseline: return "existing exact URL"
    if r.get("id","").casefold() in old_ids: return "new URL / existing station ID"
    if namekey(r["name"]) in old_names: return "new URL / same-name candidate"
    return "new URL / name not found"
# Public metadata sources only; some reuse iptv-org, so do not count them as
# independent broadcast sources. No downloading arbitrary remote playlists.
sources=[
 ("Free-TV full","https://raw.githubusercontent.com/Free-TV/IPTV/master/playlist.m3u8"),
 ("Cold Open","https://iptv.coldopen.dev/channels.m3u"),
 ("Public IPTV","https://raw.githubusercontent.com/freecasthub/public-iptv/main/playlist.m3u"),
 ("Broadcast Atlas official","https://broadcastatlas.com/official.m3u"),
 ("Nexonic public","https://nexonic-technologies.github.io/nexonic-iptv/playlists/all.m3u"),
 ("Doubo official","https://doubo.tv/assets/m3u/official-tv.m3u"),
 ("iptv-org current","https://iptv-org.github.io/iptv/index.m3u"),
]
def fetch(u,p):
    h=host(u)
    try:
        ips=sorted({x[4][0] for x in socket.getaddrinfo(h,443,socket.AF_INET,socket.SOCK_STREAM)})
        if not ips or any(not ipaddress.ip_address(x).is_global for x in ips): return False
        z=subprocess.run(["curl","--noproxy","*","--proto","=https","--fail","--silent","--show-error","--connect-timeout","8","--max-time","45","--max-filesize","35000000","--resolve",h+":443:"+ips[0],u,"-o",str(p)],timeout=50)
        return z.returncode==0
    except (OSError,ValueError,subprocess.TimeoutExpired): return False
external=defaultdict(list); source_stats=[]
for i,(n,u) in enumerate(sources):
    p=run/("source-"+str(i)+".m3u")
    rows=parse_m3u(p) if fetch(u,p) else []
    unique={r["url"] for r in rows}; delta=unique-baseline
    source_stats.append([n,len(rows),len(unique),len(delta)])
    log("外部索引",n,"取得",len(rows),"新規URL",len(delta))
    for r in rows:
        if r["url"] not in baseline: external[r["url"]].append(dict(r,source=n))
save(run/"Source coverage.csv",["source","rows","unique URLs","not in baseline"],source_stats)
# Current local public station metadata, already obtained by stage42.
b=pointer("night42")
C={str(x.get("id") or "").casefold():x for x in json.loads((b/"channels.json").read_text())}
F={(str(x.get("channel") or "").casefold(),str(x.get("id") or "").casefold()):x for x in json.loads((b/"feeds.json").read_text())}
M=defaultdict(list)
for m in json.loads((b/"streams.json").read_text()):
    if m.get("url"): M[m["url"]].append(m)
# Compare every earlier actual success against baseline; do not repeat probes.
passed={}; tested=set()
for st,filename in (("night42","new.m3u"),("active43","candidates.m3u"),("focus44","candidates.m3u")):
    try:
        p=pointer(st); urls=[r["url"] for r in parse_m3u(p/filename)]
        rows=read(p/"results.csv")
        if st=="night42": rows=[r for r in rows if r["round"]=="new"]
        if len(urls)!=len(rows): log("過去結果照合不可",st); continue
        for u,r in zip(urls,rows):
            if r["status"] not in ("alternate_not_needed","host_failure_limit"): tested.add(u)
            if r["status"]=="success": passed[u]=r.get("indexed station/feed") or r.get("name") or ""
    except (OSError,KeyError,ValueError): pass
try:
    for p in (pointer("night42")/"Kodi trial").glob("*.strm"): passed[p.read_text().strip()]=p.stem
except OSError: pass
prior_delta=[(u,n) for u,n in passed.items() if u not in baseline]
save(run/"Prior successful delta.csv",["name","host","URL difference","URL"],[[n,host(u),"absent from baseline",u] for u,n in prior_delta])
log("以前の成功URL実数",len(passed),"元リスト外",len(prior_delta),"元リスト内",len(passed)-len(prior_delta))
wanted=read(D/"15 Priority shortlist.csv")
desired=defaultdict(set)
for r in wanted: desired[(country(r.get("representative_country")),namekey(r["name"]))].add(str(r["rank"]))
faves=set()
try:
    for r in read(pointer("final48")/"Favorites names.csv"): faves.add(namekey(r["name"]))
except (OSError,KeyError): pass
targets={"US","GB","AU","CA","JP","PH"}
special=re.compile(r"\b(catfish|jersey shore|teen mom|ridiculousness|the hills|beavis and butt.head|are we there yet|00s replay|fuel tv|surfing|surf channel|top gear|motortrend|motorvision|mavtv|classic cars?|bbc earth|history hit|filmrise|comedy central)\b",re.I)
pay=re.compile(r"\b(hbo|cinemax|espn|dazn|sky sports|premier sports|digi sport|prima sport|discovery channel|disney channel|nickelodeon|cartoon network|axn)\b",re.I)
block=re.compile(r"geo.?block|subscription|pay.per.view|drm|login required|password|token required|adult|xxx",re.I)
suspect=("rundle.tv","mov3.co","stmify.com","freem3u.xyz","alwaysdata.net","onrender.com","dynu.net","vavoo","jmp2.uk","i.mjh.nz","bit.ly","tinyurl.com")
providers=("pluto.tv","plex.tv","samsungtvplus.com","rakuten.tv","xumo.com","xumo.tv")
cdn=("akamaized.net","akamaihd.net","cloudfront.net","fastly.net","wurl.com","wurl.tv","amagi.tv","amagi.com","streamtheworld.com")
def allowed(u):
    try:
        p=urlsplit(u)
        if p.scheme not in ("https","http") or not p.hostname or p.username or p.password or p.port not in (None,80,443) or p.fragment or "|" in u or len(u)>2000 or any(s in p.hostname for s in suspect): return False
        try: ipaddress.ip_address(p.hostname); return False
        except ValueError: pass
        if "." not in p.hostname: return False
        # Never modify original query parameters. No signed/access tokens,
        # country overrides, client impersonation or ad-removal variants.
        keys={"v","version","format","quality","profile","hd","sd","lang","language","audio","video","output"}
        if p.query and any(k.casefold() not in keys or len(v)>80 for k,v in parse_qsl(p.query,keep_blank_values=True)): return False
        return True
    except ValueError: return False
def owner(h,w):
    wh=host(w)
    if wh.startswith("www."): wh=wh[4:]
    return bool(wh and not any(suff(wh,d) for d in cdn+providers+("youtube.com","facebook.com","github.io","wordpress.com","wixsite.com","blogspot.com")) and suff(h,wh))
# Use exact source records. Public-source curation is an evidence lead,
# not blanket proof of rights. Generic CDN alone is not enough.
out=[]; queue=[]; reasons=Counter()
for u,rs in external.items():
    r=rs[0]; names=[x["name"] for x in rs]; label=r["name"]; h=host(u)
    srcs=sorted({x["source"] for x in rs}); ids={x["id"].casefold() for x in rs if x["id"]}
    ms=M.get(u,[])
    mids={str(m.get("channel") or "").casefold() for m in ms if m.get("channel")}
    if len(mids)==1: ids.update(mids)
    cs=[C[i] for i in ids if i in C]; c=cs[0] if len(cs)==1 else {}
    ct=country(c.get("country") or r.get("country"))
    if not ct:
        for i in ids:
            m=re.search(r"\.([a-z]{2})$",i)
            if m: ct=country(m.group(1)); break
    if not ct:
        g=r.get("group","")
        if g: ct=country(g) if country(g) in targets else ""
    n=str(c.get("name") or label)
    ranks=set()
    for a in names+[n]+(c.get("alt_names") or []): ranks.update(desired.get((ct,namekey(a)),()))
    identity="new URL / existing station ID" if ids & old_ids else difference(r)
    own=owner(h,c.get("website") or "")
    platform=any(suff(h,d) for d in providers)
    curated="Cold Open" in srcs
    official_list=any(x in srcs for x in ("Broadcast Atlas official","Public IPTV","Nexonic public"))
    # Cold Open supplies a specific publisher-provenance policy. For other
    # indexes require first-party domain, public platform, or corroboration.
    evidence="first-party domain" if own else "curated publisher-provenance lead" if curated else "public platform lead" if platform else "corroborated public-list lead" if official_list and len(srcs)>=2 and not any(suff(h,d) for d in cdn) else ""
    priority=0 if ranks or any(namekey(x) in faves for x in names) else 1 if special.search(n+" "+" ".join(names)) else 2 if ct in targets else 3
    reason=""
    if u in passed: reason="prior success"
    elif u in tested: reason="prior tested"
    elif not allowed(u): reason="URL / access review"
    elif any(x["special"] or block.search(x["flags"]) for x in rs) or any(m.get("referrer") or m.get("user_agent") or block.search(str(m.get("labels"))) for m in ms): reason="restriction / special options"
    elif c.get("is_nsfw") or pay.search(n+" "+" ".join(names)): reason="premium or unsuitable review"
    elif not evidence: reason="source review"
    elif priority==3 and not curated: reason="outside target"
    else: reason="eligible"
    reasons[reason]+=1
    out.append([identity,n,ct,",".join(sorted(ids)),h,",".join(srcs),evidence,reason,u])
    if reason=="eligible": queue.append((priority,n,ct,",".join(sorted(ids)),u,evidence,identity,",".join(srcs)))
save(run/"External URL delta private.csv",["difference","station","country","station ID leads","host","sources","evidence","decision","URL"],out)
log("外部新規一意URL",len(external),"選定理由",dict(reasons))
# Round robin by station ID/name, with preferred content first.
buckets=defaultdict(list)
for row in sorted(queue,key=lambda x:(x[0],x[2],x[1],x[4])):
    buckets[(row[0],row[2],row[3] or namekey(row[1]))].append(row)
keys=sorted(buckets)
queue=[buckets[k][i] for i in range(4) for k in keys if len(buckets[k])>i][:350]
log("今回の新規URL検証数",len(queue))
# Save direct trials only from source-attributable successes. A separate folder,
# never silently modify or overwrite the user's existing M3U/PVR.
dest=D/"33 Direct test"/"50 External supplement"; dest.mkdir(exist_ok=True)
m3u=dest/"External supplement.m3u"
good=[]; result_counts=Counter(); failures=Counter()
def record_trial(n,ct,u,evidence):
    if any(x[2]==u for x in good): return
    good.append((n,ct,u,evidence))
    label=(ct+" "+n).strip(); fn=re.sub(r'[\\/:*?"<>|\r\n]','_',label)[:100]
    (dest/(f"{len(good):03d} "+fn+".strm")).write_text(u+"\n",encoding="utf-8")
    tmp=m3u.with_suffix(".tmp")
    tmp.write_text("#EXTM3U\n"+"".join('#EXTINF:-1 group-title="External supplement",'+(" ".join((c+" "+n).split()))+"\n"+u+"\n" for n,c,u,e in good),encoding="utf-8"); tmp.replace(m3u)
# Earlier verified candidates may enter the trial only if they have the same
# first-party/curated source evidence and no known restrictions.
by_url={r[8]:r for r in out}
for u,n in prior_delta:
    r=by_url.get(u)
    if not r or not allowed(u) or pay.search(r[1]) or any(x["special"] or block.search(x["flags"]) for x in external[u]): continue
    if r[6] in ("first-party domain","curated publisher-provenance lead") and all(not(m.get("referrer") or m.get("user_agent") or block.search(str(m.get("labels")))) for m in M.get(u,[])):
        record_trial(r[1],r[2],u,r[6])
log("過去成功の外部差分から試聴追加",len(good))
if queue:
    db=run/"trial.sqlite3"; lookup={}
    with (run/"Candidates.m3u").open("w",encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for i,r in enumerate(queue,1):
            t=f"WT50_{i:04d}"; lookup[t]=r
            f.write(f'#EXTINF:-1 tvg-id="{t}",{t}\n{r[4]}\n')
    cli(db,"import-m3u",str(run/"Candidates.m3u"),"--source","external-public-delta",check=True)
    cli(db,"export-csv",str(run/"map.csv"),check=True)
    ids={r["name"]:r["stream_id"] for r in read(run/"map.csv") if r["name"] in lookup}
    if len(ids)!=len(lookup): raise SystemExit("ID照合不一致。配信接続なし")
    with (run/"Results.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f); w.writerow(["name","country","difference","host","sources","evidence","status"]); f.flush()
        for i,(t,r) in enumerate(lookup.items(),1):
            if time.monotonic()>=deadline: log("時間上限"); break
            _,n,ct,cid,u,ev,diff,ss=r; h=host(u)
            if failures[h]>=3: status="host failure limit"
            else:
                log(f"[{i}/{len(queue)}]",ct,n,diff)
                try:
                    cli(db,"probe","--retry","--stream-id",str(ids[t]),"--limit","1","--confirm-isolation",timeout=65,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    with sqlite3.connect(db) as con: z=con.execute("SELECT status FROM checks WHERE stream_id=? ORDER BY rowid DESC LIMIT 1",(ids[t],)).fetchone()
                    status=str(z[0]) if z else "no_result"
                except subprocess.TimeoutExpired: status="timeout"
                if status=="success":
                    failures[h]=0
                    if ev in ("first-party domain","curated publisher-provenance lead"):
                        record_trial(n,ct,u,ev)
                else:
                    failures[h]+=1
                # No wait rounds. Only spacing between network requests.
                time.sleep(3)
            result_counts[status]+=1; w.writerow([n,ct,diff,h,ss,ev,status]); f.flush()
            log("結果",status)
# A local metadata report without raw URL links. Trial folder and private CSV
# are separate; no automatic publication of unreviewed third-party leads.
save(run/"Supplement trial.csv",["name","country","URL","evidence"],good)
log("結果集計",dict(result_counts))
log("新規外部URL技術成功",result_counts["success"],"試聴追加合計",len(good))
log("差分の分類",dict(Counter(r[0] for r in out)))
log("試聴用",dest)
log("詳細保存先",run)
log("=== 作業50 完了 ===")
