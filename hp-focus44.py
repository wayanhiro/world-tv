#!/usr/bin/env python3
"""Bounded multi-stage public-TV discovery and stability checks on the isolated HP.
No changes to the active Kodi profile or original database."""
import csv, json, re, sqlite3, subprocess, sys, tempfile, time, shutil, socket, ipaddress, fcntl, unicodedata, html
from pathlib import Path
from urllib.parse import urlsplit, parse_qsl, urljoin
from collections import Counter, defaultdict
from datetime import datetime
H=Path.home(); A=H/".local/share/worldtv/WorldTV-1.2.0"; O=A.parent/"ops"; D=H/"Desktop/World TV"
O.mkdir(exist_ok=True)
lock=(O/"focus44.lock").open("a")
try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError: raise SystemExit("作業44は既に実行中")
subprocess.run([sys.executable,"-m","worldtv","preflight"],cwd=A,check=True)
def read(p):
    with p.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def norm(s): return "".join(c for c in unicodedata.normalize("NFKC",str(s or "")).casefold() if c.isalnum())
def host(u):
    try: return urlsplit(u).hostname or ""
    except ValueError: return ""
def suffix(h,d): return bool(d) and (h==d or h.endswith("."+d))
def now(): return datetime.now().astimezone().isoformat(timespec="seconds")
def restricted(s): return bool(re.search(r"geo.?block|subscription|pay.per.view|drm|login required|password|token required",str(s),re.I))
def geturl(r): return (r.get("url") or r.get("stream_url") or "").strip()
def cli(db,*args,**kw): return subprocess.run([sys.executable,"-m","worldtv","--db",str(db),*args],cwd=A,**kw)
wanted=read(D/"15 Priority shortlist.csv")
if len(wanted)!=226: raise SystemExit("固定226枠不一致")
R={str(r["rank"]):r for r in wanted}
run=Path(tempfile.mkdtemp(prefix="focus44-",dir=D)); (O/"focus44-latest.txt").write_text(str(run)+"\n")
trial=run/"Kodi trial"; trial.mkdir()
started=time.monotonic(); deadline=started+3*3600
def elapsed(): return time.monotonic()-started
def log(*a): print(now(),*a,flush=True)
def pointer(name): return Path((O/(name+"-latest.txt")).read_text().strip())
def fetch(u,p,limit=25000000):
    # Fixed public metadata hosts, HTTPS only; no redirect, authentication or cookies.
    return subprocess.run(["curl","--proto","=https","--fail","--silent","--show-error","--connect-timeout","8","--max-time","35","--max-filesize",str(limit),u,"-o",str(p)]).returncode==0
def stream_ok(u):
    try:
        p=urlsplit(u)
        if p.scheme not in ("http","https") or not p.hostname or p.username or p.password or p.port not in (None,80,443) or p.fragment: return False
        try: ipaddress.ip_address(p.hostname); return False
        except ValueError: pass
        if "." not in p.hostname or len(u)>1800: return False
        # Allow ordinary non-authenticated query parameters; not signed/access tokens,
        # region overrides, or special client impersonation.
        if p.query:
            allowed={"v","version","format","quality","profile","hd","sd","lang","language","audio","video","output"}
            pairs=parse_qsl(p.query,keep_blank_values=True)
            if not pairs or any(k.casefold() not in allowed or len(v)>80 for k,v in pairs): return False
        return True
    except ValueError: return False
suspect=("rundle.tv","mov3.co","stmify.com","freem3u.xyz","daydreamer-json.cc","alwaysdata.net","onrender.com","dynu.net","fuelmedia.io","vavoo","redge.media")
def safehost(h): return h and not any(x in h for x in suspect)
cdn=("akamaized.net","akamaihd.net","cloudfront.net","fastly.net","wurl.com","wurl.tv","amagi.tv","amagi.com","pluto.tv","plex.tv","samsungtvplus.com","rakuten.tv","broadpeak.io","streamtheworld.com","bitmovin.com")
generic=("youtube.com","facebook.com","wordpress.com","blogspot.com","github.io","wixsite.com","x.com","instagram.com","linktr.ee","vimeo.com")+cdn
def owner_match(h,w):
    wh=host(w)
    if wh.startswith("www."): wh=wh[4:]
    return bool(wh and not any(suffix(wh,x) for x in generic) and suffix(h,wh))
def public_type(name,cat):
    if re.search(r"\b(HBO|Cinemax|ESPN|DAZN|Sky Sports|Digi Sport|Prima Sport|Discovery Channel|Disney Channel|Nickelodeon|Cartoon Network)\b",name,re.I) and "fast" not in cat: return False
    return ("fast" in cat or bool(re.search(r"\b(pluto|plex|news|weather|world.japan|red bull tv|MTV (Catfish|Dating|Jersey Shore|Teen Mom|Ridiculousness|The Hills))\b",name,re.I)) or cat in ("us","jp","english","ph","other") or any(x in cat for x in ("terrestrial","public","地上","民放")))

base=pointer("night42")
C={str(c.get("id") or "").casefold():c for c in json.loads((base/"channels.json").read_text())}
F={(str(f.get("channel") or "").casefold(),str(f.get("id") or "").casefold()):f for f in json.loads((base/"feeds.json").read_text())}
streams=json.loads((base/"streams.json").read_text())
M=defaultdict(list)
for m in streams:
    if m.get("url"): M[m["url"]].append(m)
def meta(m):
    cid=str(m.get("channel") or "").casefold(); fid=str(m.get("feed") or "").casefold()
    return C.get(cid,{}),F.get((cid,fid),{})
def country(c):
    t=str(c.get("country") or "").upper().strip()
    return {"UK":"GB","UNITED KINGDOM":"GB","UNITED STATES":"US","USA":"US","JAPAN":"JP","CANADA":"CA","AUSTRALIA":"AU","PHILIPPINES":"PH"}.get(t,t)
def metadata_allowed(m):
    return not(m.get("referrer") or m.get("user_agent") or restricted(str(m.get("labels"))+" "+str(m.get("title"))))
def m3u_urls(p):
    return [x.strip() for x in p.read_text().splitlines() if x.startswith(("http://","https://"))] if p.is_file() else []
# Preserve previous results. Do not count skipped alternatives as attempted.
seen=set()
for stage in ("direct35","direct36","ready37","active43"):
    try: seen.update(m3u_urls(pointer(stage)/"candidates.m3u"))
    except OSError: pass
old_urls=m3u_urls(base/"new.m3u")
old_rows=[r for r in read(base/"results.csv") if r["round"]=="new"]
for u,r in zip(old_urls,old_rows):
    if r["status"] not in ("alternate_not_needed","host_failure_limit"): seen.add(u)
prior={}
for p in (base/"Kodi trial").glob("*.strm"):
    u=p.read_text().strip()
    if stream_ok(u): prior[p.stem]=u; seen.add(u)
# Existing 18 candidates: record exact indexed station/feed identities, not just display labels.
with (run/"Previous success identity.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["previous label","indexed channel","indexed country","feed","feed name","host","owner domain match","status"])
    for n,u in prior.items():
        ms=M.get(u,[])
        if not ms: w.writerow([n,"","","","",host(u),False,"metadata not found"])
        for m in ms:
            c,feed=meta(m)
            w.writerow([n,c.get("name"),c.get("country"),m.get("feed"),feed.get("name"),host(u),owner_match(host(u),c.get("website") or ""),"technical success; identity and rights require review"])
        log("既存候補の索引照合",n,[(meta(m)[0].get("name"),meta(m)[0].get("country"),m.get("feed")) for m in ms][:5])
# Build station aliases and existing exact station IDs. Alternative regional feeds
# are explicitly labelled; never equate a local affiliate to national network content.
norm_w=defaultdict(set)
for k,r in R.items(): norm_w[norm(r["name"])].add(k)
exact=defaultdict(set)
try:
    ids=defaultdict(set)
    for a in read(D/"15 Exact HP alternatives.csv"): ids[str(a["stream_id"])].add(str(a["rank"]))
    for p in list(O.rglob("HP照合_全A.csv"))+list(O.rglob("HP照合.csv")):
        for r in read(p):
            if r.get("照合結果")=="局ID・フィード一致":
                exact[str(r.get("公開局ID") or "").casefold()].update(ids.get(str(r.get("HP配信ID")),()))
except (OSError,KeyError) as e: log("照合表注意",type(e).__name__)
targets={"US","JP","GB","AU","CA","PH"}
fast_names=re.compile(r"\b(catfish|jersey shore|teen mom|ridiculousness|the hills|dating|mtv|surf|fuel tv|red bull|motortrend|top gear|classic car|motorvision|mavtv|pbs kids|bbc drama|bbc earth|history|documentary|nature|wildlife|filmrise|comedy central)\b",re.I)
network_names=re.compile(r"\b(abc|cbs|nbc|fox|pbs|the cw|ion|bbc|itv|channel 4|channel 5|cbc|ctv|global news|citynews|abc australia|sbs|gma|ptv|tv5|nhk)\b",re.I)
public_news=re.compile(r"\b(news|weather|sports news)\b",re.I)
providers=("pluto.tv","plex.tv","samsungtvplus.com","rakuten.tv","xumo.com","xumo.tv")
public_names=re.compile(r"\b(public|community|government|legislative|educational|university|news|weather|pbs|c.span|abc|nbc|cbs|fox|ion|the cw|nhk|ptv|gma|bbc)\b",re.I)
pay_names=re.compile(r"\b(hbo|cinemax|espn|dazn|sky sports|premier sports|digi sport|prima sport|discovery channel|disney channel|nickelodeon|cartoon network)\b",re.I)
queue=[]; reasons=Counter(); picked=set()
for m in streams:
    u=str(m.get("url") or ""); h=host(u)
    if u in seen or u in picked or not stream_ok(u) or not safehost(h) or not metadata_allowed(m): continue
    c,feed=meta(m); n=str(c.get("name") or ""); ct=country(c); fn=str(feed.get("name") or m.get("feed") or "")
    if not n or restricted(n+" "+fn) or c.get("is_nsfw"): continue
    cid=str(m.get("channel") or "").casefold()
    ranks=set(exact.get(cid,()))
    for name in [n]+(c.get("alt_names") or []):
        ranks.update(norm_w.get(norm(name),()))
    # Country-match wanted names; do not accidentally match a Bolivian CTV.
    ranks={k for k in ranks if country({"country":R[k].get("representative_country")})==ct}
    cat=" ".join(c.get("categories") or [])
    lang=" ".join((feed.get("languages") or [])+(c.get("languages") or [])).casefold()
    owner=owner_match(h,c.get("website") or "")
    provider=any(suffix(h,x) for x in providers)
    professional=any(suffix(h,x) for x in cdn)
    # Keep programme-specific FAST candidates distinct from pay-TV channel names.
    name=n+" "+fn
    specific_fast=bool(fast_names.search(name)) and not pay_names.search(n)
    english=bool(re.search(r"\b(eng|en|english|jpn|ja|japanese|tgl|fil|tagalog|filipino)\b",lang))
    free_network=ct in targets and bool(network_names.search(n)) and not pay_names.search(n)
    free_news=ct in targets and bool(public_news.search(n)) and not pay_names.search(n)
    if pay_names.search(n) or restricted(name): continue
    if ranks and (owner or provider or (professional and (free_network or free_news or specific_fast))):
        priority=0; reason="wanted country and station / alternative public feed"
    elif specific_fast and (ct in targets or english) and (provider or owner or professional):
        priority=1; reason="desired programme / FAST delivery lead"
    elif free_network and (owner or professional):
        priority=2; reason="target-country network / public delivery lead"
    elif free_news and (owner or professional) and english:
        priority=3; reason="target-country English news / public delivery lead"
    else: continue
    rank=min(ranks,key=int) if ranks else ""
    label=n+((" / "+fn) if fn and norm(fn)!=norm(n) else "")
    queue.append((priority,rank,label,u,reason,ct,cid,fn))
    picked.add(u); reasons[reason]+=1
# Include previously skipped alternative URLs only if attributable, already covered above.
# Spread the work across station IDs and country groups rather than hammering one host.
buckets=defaultdict(list)
for row in sorted(queue,key=lambda r:(r[0],int(r[1]) if r[1] else 999,r[5],r[2])):
    buckets[(row[0],row[6])].append(row)
keys=sorted(buckets,key=lambda k:(k[0],int(buckets[k][0][1]) if buckets[k][0][1] else 999,k[1]))
queue=[buckets[k][j] for j in range(4) for k in keys if len(buckets[k])>j][:200]
log("追加候補選定:",len(queue),dict(reasons))
with (run/"New candidates.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["priority","wanted rank","indexed station/feed","host","reason","country","station ID","feed"])
    w.writerows([[a,b,c,host(d),e,f,g,h] for a,b,c,d,e,f,g,h in queue])
# Keep prior successful trial files separate, without changing the existing Kodi source.
for p in (base/"Kodi trial").glob("*.strm"): shutil.copy2(p,trial/p.name)
# Reuse the already registered Videos source, with a NEW subdirectory.
# Only previously validated public-source candidates are copied; indexed regional
# feeds and professional CDN leads remain in the separate technical-review folder.
source=D/"33 Direct test"
if not source.is_dir(): source=D
ready=source/"44 Public TV trial"
ready.mkdir(exist_ok=True)
confirmed_public={"NHK WORLD-JAPAN","France 24 English","DW English","ABC News Australia","CBS News 24_7","FOX Weather","GB News","Red Bull TV","Bloomberg Originals"}
for p in (base/"Kodi trial").glob("*.strm"):
    if p.stem in confirmed_public and not (ready/p.name).exists(): shutil.copy2(p,ready/p.name)
log("Kodi 既存ソース内の試聴フォルダ:",ready)
log("既存の公開放送試聴候補:",len(list(ready.glob("*.strm"))))

total=Counter(); good={}; failures=Counter(); consecutive=0
if queue:
    db=run/"new.sqlite3"; lookup={}
    p=run/"candidates.m3u"
    with p.open("w",encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for i,r in enumerate(queue,1):
            t=f"WT44_{i:03d}"; lookup[t]=r
            f.write(f'#EXTINF:-1 tvg-id="{t}",{t}\n{r[3]}\n')
    cli(db,"import-m3u",str(p),"--source","public-first-party-candidate",check=True)
    cli(db,"export-csv",str(run/"map.csv"),check=True)
    ids={r["name"]:r["stream_id"] for r in read(run/"map.csv") if r["name"] in lookup}
    if len(ids)!=len(lookup): raise SystemExit("ID照合不一致。接続なし")
    with (run/"results.csv").open("w",encoding="utf-8",newline="") as fp:
        w=csv.writer(fp); w.writerow(["time","rank","indexed station/feed","country","host","source","status"]); fp.flush()
        for i,(t,r) in enumerate(lookup.items(),1):
            if time.monotonic()>=deadline: log("時間上限"); break
            _,rank,n,u,reason,ct,cid,fn=r; h=host(u)
            if failures[h]>=3: status="host_failure_limit"
            else:
                log(f"[{i}/{len(queue)}]",ct,n)
                try:
                    cli(db,"probe","--retry","--stream-id",str(ids[t]),"--limit","1","--confirm-isolation",timeout=65,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    with sqlite3.connect(db) as con: z=con.execute("SELECT status FROM checks WHERE stream_id=? ORDER BY rowid DESC LIMIT 1",(ids[t],)).fetchone()
                    status=str(z[0]) if z else "no_result"
                except subprocess.TimeoutExpired: status="timeout"
                if status=="success":
                    good[n]=u; consecutive=0; failures[h]=0
                    fn=re.sub(r'[\\/:*?"<>|\r\n]','_',ct+" "+n)[:120]+".strm"
                    (trial/fn).write_text(u+"\n",encoding="utf-8")
                else: consecutive+=1; failures[h]+=1
                time.sleep(3)
            total[status]+=1; w.writerow([now(),rank,n,ct,h,reason,status]); fp.flush()
            log("結果:",status)
            if consecutive>=15: log("連続失敗上限"); break
# No scheduled idle intervals: finish as soon as useful work is exhausted.
log("結果集計:",dict(total))
log("新規技術成功候補:",len(good),"既存:",len(prior))
log("新規成功:",", ".join(good))
log("Kodiから開く公開放送試聴フォルダ:",ready)
log("保存先:",run)
log("=== 作業44 完了 ===")
