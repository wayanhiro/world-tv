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
lock=(O/"night42.lock").open("a")
try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError: raise SystemExit("作業42は既に実行中")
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
run=Path(tempfile.mkdtemp(prefix="night42-",dir=D)); (O/"night42-latest.txt").write_text(str(run)+"\n")
trial=run/"Kodi trial"; trial.mkdir()
started=time.monotonic(); deadline=started+6*3600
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
success={}; previously=set(); history={}
for stage in ("direct35","direct36","ready37"):
    try:
        p=pointer(stage)
        f=p/"candidates.m3u"
        if f.is_file(): previously.update(l.strip() for l in f.read_text().splitlines() if l.startswith(("http://","https://")))
        if stage=="ready37":
            for f in (p/"Kodi trial").glob("*.strm"):
                u=f.read_text().strip(); n=re.sub(r"^\d+ ","",f.stem)
                if stream_ok(u) and safehost(host(u)):
                    success[n]=u
    except (OSError,ValueError): pass
def write_trial():
    for n,u in success.items():
        fn=re.sub(r'[\\/:*?"<>|\r\n]','_',n)[:100]+".strm"; p=trial/fn
        if not p.exists(): p.write_text(u+"\n",encoding="utf-8")
    p=trial/"Technical trial.m3u"; t=p.with_suffix(".tmp")
    t.write_text("#EXTM3U\n"+"".join("#EXTINF:-1,"+n.replace("\n"," ")+"\n"+u+"\n" for n,u in success.items()),encoding="utf-8"); t.replace(p)
write_trial(); log("引継ぎ技術成功局:",len(success))
# Load current station/stream metadata; if a refresh fails use the prior local snapshot.
data={}
for key in ("channels","feeds","streams"):
    p=run/(key+".json")
    if not fetch("https://iptv-org.github.io/api/"+key+".json",p):
        try: shutil.copy2(pointer("direct36")/(key+".json"),p)
        except OSError: continue
    try:
        x=json.loads(p.read_text())
        if isinstance(x,list): data[key]=x
    except (ValueError,OSError): pass
    log("索引",key,len(data.get(key,[])))
C={str(r.get("id") or "").casefold():r for r in data.get("channels",[]) if isinstance(r,dict)}
F={(str(r.get("channel") or "").casefold(),str(r.get("id") or "").casefold()):r for r in data.get("feeds",[]) if isinstance(r,dict)}
M=defaultdict(list)
for r in data.get("streams",[]):
    if isinstance(r,dict) and r.get("url"): M[str(r["url"])].append(r)
def country(s):
    s=str(s or "").upper().strip()
    return "GB" if s=="UK" else s
nameindex=defaultdict(set)
for rank,r in R.items(): nameindex[(country(r.get("representative_country")),norm(r["name"]))].add(rank)
stationmap=defaultdict(set); exact=defaultdict(set)
for cid,c in C.items():
    for n in [c.get("name","")]+(c.get("alt_names") or []):
        for rank in nameindex.get((country(c.get("country")),norm(n)),()): stationmap[cid].add(rank)
try:
    ids=defaultdict(set)
    for a in read(D/"15 Exact HP alternatives.csv"): ids[str(a["stream_id"])].add(str(a["rank"]))
    for p in list(O.rglob("HP照合_全A.csv"))+list(O.rglob("HP照合.csv")):
        for r in read(p):
            if r.get("照合結果")!="局ID・フィード一致": continue
            for rank in ids.get(str(r.get("HP配信ID")),()):
                cid=str(r.get("公開局ID") or "").casefold(); fid=str(r.get("公開フィードID") or "").casefold()
                if cid: exact[(cid,fid)].add(rank)
except (OSError,KeyError) as e: log("照合表注意:",type(e).__name__)
def for_ranks(m):
    cid=str(m.get("channel") or "").casefold(); fid=str(m.get("feed") or "").casefold()
    feed=F.get((cid,fid),{})
    ranks=exact.get((cid,fid),set())
    if not ranks and (not fid or feed.get("is_main") is True or fid in ("hd","sd","uhd")):
        ranks=exact.get((cid,""),set()) | stationmap.get(cid,set())
    return ranks
def metadata_allowed(m):
    return not (m.get("referrer") or m.get("user_agent") or restricted(str(m.get("labels"))+" "+str(m.get("title"))))
def candidate_allowed(rank,u,m=None):
    if not stream_ok(u) or not safehost(host(u)): return False
    r=R[rank]; n=r["name"]; cat=str(r.get("category") or "").casefold()
    if restricted(n): return False
    if m:
        if not metadata_allowed(m): return False
        c=C.get(str(m.get("channel") or "").casefold(),{})
        if owner_match(host(u),c.get("website") or ""): return True
        # Ordinary professional CDN on exact free/FAST station match; not authorization.
        return public_type(n,cat) and any(suffix(host(u),x) for x in cdn)
    return False
# Phase A: local exact alternatives, including URLs that were never GET/decoded.
# Keep source metadata; do not treat missing ownership alone as a playback failure.
local_csv=run/"local.csv"
cli(A/"tv.sqlite3","export-csv",str(local_csv),check=True)
local={str(r["stream_id"]):r for r in read(local_csv)}
queue=[]; seen=set(previously)|set(success.values()); reject=Counter(); byrank=Counter()
def enqueue(rank,n,u,source):
    if u in seen or byrank[rank or n]>=5: return
    seen.add(u); byrank[rank or n]+=1; queue.append((rank,n,u,source))
for a in read(D/"15 Exact HP alternatives.csv"):
    rank=str(a["rank"]); r=local.get(str(a["stream_id"]))
    if rank not in R or not r: continue
    u=geturl(r); n=R[rank]["name"]
    if any(r.get(k,"unreviewed") not in ("","unreviewed",v) for k,v in (("rights_status","confirmed"),("contract_status","public"),("safety_status","reviewed"))) or restricted(r.get("name")):
        reject["local_restriction"]+=1; continue
    if r.get("status")=="success": reject["local_previous_success"]+=1; continue
    if any(candidate_allowed(rank,u,m) for m in M.get(u,())):
        enqueue(rank,n,u,"local exact / public metadata")
    elif (stream_ok(u) and safehost(host(u)) and public_type(n,str(R[rank].get("category") or "").casefold())
          and not re.search(r"\b(HBO|Cinemax|ESPN|DAZN|Sky Sports|Digi Sport|Prima Sport|Discovery Channel|Disney Channel|Nickelodeon|Cartoon Network)\b",n,re.I)
          and urlsplit(u).path.lower().endswith((".m3u8",".ts",".mp4"))
          and not any(not metadata_allowed(m) for m in M.get(u,()))):
        # Exact prior station/feed lead, public media path, no known access restriction.
        # This is a technical test only, never an authorization or publication decision.
        enqueue(rank,n,u,"local exact / unreviewed public-media lead")
    else: reject["local_source_review"]+=1
log("A 既存候補:",len(queue),dict(reject))
# Phase B: current index, including new URLs and official-domain query variants.
before=len(queue)
for u,ms in M.items():
    for m in ms:
        for rank in sorted(for_ranks(m),key=int):
            if rank in R and candidate_allowed(rank,u,m): enqueue(rank,R[rank]["name"],u,"current index / exact feed")
log("B 最新索引追加:",len(queue)-before)
# Phase C: explicit first-party public live pages. Download HTML, not scripts;
# all addresses pinned to a global IPv4, no redirects or login.
pages=[
("NHK WORLD-JAPAN","https://www3.nhk.or.jp/nhkworld/en/live_tv/",("nhk.or.jp","hls.nhkworld.jp")),
("ABC News Live","https://abcnews.com/Live",("abcnews.com","abcnews-streams.akamaized.net")),
("CBS News 24/7","https://www.cbsnews.com/live/",("cbsnews.com",)),
("NBC News NOW","https://www.nbcnews.com/now",("nbcnews.com","nbcnewsdigital-static.nbcuni.com")),
("LiveNOW from FOX","https://www.livenowfox.com/live",("livenowfox.com","fox.com")),
("FOX Weather","https://www.foxweather.com/",("foxweather.com","fox.com")),
("ABC News Australia","https://www.abc.net.au/news/",("abc.net.au","abc-news-dmd-streams-1.akamaized.net")),
("CBC News","https://www.cbc.ca/news",("cbc.ca",)),
("CityNews","https://toronto.citynews.ca/",("citynews.ca",)),
("GB News","https://www.gbnews.com/",("gbnews.com","live-gbnews.simplestreamcdn.com")),
("France 24 English","https://www.france24.com/en/live",("france24.com",)),
("DW English","https://www.dw.com/en/live-tv/channel-english",("dw.com","dwamdstream102.akamaized.net")),
("Al Jazeera English","https://www.aljazeera.com/video/live/",("aljazeera.com","live-hls-web-aje.getaj.net")),
("GMA News","https://www.gmanetwork.com/news/",("gmanetwork.com",)),
("PTV Philippines","https://ptvnews.ph/",("ptvnews.ph",)),
("Red Bull TV","https://www.redbull.com/int-en/tv",("redbull.com","redbull.tv")),
("Weathernews","https://weathernews.jp/",("weathernews.jp",)),
]
def pinned_page(u,p):
    h=host(u)
    try:
        ips=sorted({x[4][0] for x in socket.getaddrinfo(h,443,socket.AF_INET,socket.SOCK_STREAM)})
        if not ips or any(not ipaddress.ip_address(x).is_global for x in ips): return False
    except (OSError,ValueError): return False
    return subprocess.run(["curl","--noproxy","*","--proto","=https","--fail","--silent","--show-error","--connect-timeout","6","--max-time","15","--max-filesize","2000000","--resolve",h+":443:"+ips[0],u,"-o",str(p)]).returncode==0
before=len(queue)
for j,(n,u,domains) in enumerate(pages):
    p=run/("public-page-"+str(j)+".html")
    if pinned_page(u,p):
        txt=html.unescape(p.read_text(errors="replace")).replace(r"\/","/").replace(r"\u002F","/").replace(r"\u0026","&")
        for v in re.findall(r'https?://[^\s"\'<>\\]+?\.m3u8(?:\?[^\s"\'<>\\]*)?',txt,re.I)[:40]:
            if stream_ok(v) and safehost(host(v)) and any(suffix(host(v),d) for d in domains):
                ranks=[k for k,r in R.items() if norm(r["name"])==norm(n)]
                enqueue(ranks[0] if len(ranks)==1 else "",n,v,"first-party public page")
    time.sleep(2)
log("C 公式ページ追加:",len(queue)-before)
# Phase D: official platform entry points for desired content. Save links only;
# do not extract signed manifests, fake a country or bypass advertising.
links=[("Pluto TV","https://pluto.tv/"),("Plex Live TV","https://www.plex.tv/ja/live-tv-channels/"),("TVer","https://tver.jp/"),("NHK ONE","https://www.nhk.jp/"),("ABEMA","https://abema.tv/")]+[(n,u) for n,u,_ in pages]
(run/"Official viewing.html").write_text('<!doctype html><meta charset="utf-8"><h1>公式視聴経路</h1><p>日本での視聴可否は未確認。サービスごとの条件に従う。</p>'+''.join('<p><a href="'+html.escape(u,quote=True)+'">'+html.escape(n)+'</a></p>' for n,u in links),encoding="utf-8")
# Round-robin across stations; prioritize fixed wanted stations.
groups=defaultdict(list)
for row in queue: groups[row[0] or row[1]].append(row)
keys=sorted(groups,key=lambda x:(0,int(x)) if x.isdigit() else (1,x))
queue=[groups[k][j] for j in range(5) for k in keys if len(groups[k])>j][:220]
log("新規デコード候補:",len(queue),"枠:",len(keys))
# New isolated trial DBs, no writing original DB, no publishing ordinary PVR.
total=Counter(); newgood=set(); failures=Counter(); halted=set()
report=run/"results.csv"
with report.open("w",encoding="utf-8",newline="") as fp:
    w=csv.writer(fp); w.writerow(["time","round","rank","name","host","source","status"]); fp.flush()
    def batch(rows,roundname,limit):
        if not rows: return
        db=run/(roundname+".sqlite3"); lookup={}
        m=run/(roundname+".m3u")
        with m.open("w",encoding="utf-8") as f:
            f.write("#EXTM3U\n")
            for i,row in enumerate(rows,1):
                t=f"WT42_{i:03d}"; lookup[t]=row
                f.write(f'#EXTINF:-1 tvg-id="{t}",{t}\n{row[2]}\n')
        cli(db,"import-m3u",str(m),"--source","public-tv-technical-candidate",check=True)
        p=run/(roundname+"-map.csv"); cli(db,"export-csv",str(p),check=True)
        ids={r["name"]:r["stream_id"] for r in read(p) if r["name"] in lookup}
        if len(ids)!=len(lookup): log("ID照合失敗",roundname); return
        consecutive=0
        for i,(t,(rank,n,u,source)) in enumerate(lookup.items(),1):
            if time.monotonic()>=deadline or i>limit: break
            h=host(u)
            if h in halted: status="host_failure_limit"
            elif roundname=="new" and rank and rank in newgood: status="alternate_not_needed"
            else:
                log(roundname,f"{i}/{len(lookup)}",rank,n)
                try:
                    cli(db,"probe","--retry","--stream-id",str(ids[t]),"--limit","1","--confirm-isolation",timeout=65,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    with sqlite3.connect(db) as con: z=con.execute("SELECT status FROM checks WHERE stream_id=? ORDER BY rowid DESC LIMIT 1",(ids[t],)).fetchone()
                    status=str(z[0]) if z else "no_result"
                except subprocess.TimeoutExpired: status="timeout"
                if status=="success":
                    consecutive=0; failures[h]=0
                    if roundname=="new":
                        if rank: newgood.add(rank)
                        if n not in success and source!="local exact / unreviewed public-media lead": success[n]=u; write_trial()
                else:
                    consecutive+=1; failures[h]+=1
                    if failures[h]>=3: halted.add(h)
                time.sleep(4)
            total[(roundname,status)]+=1; w.writerow([now(),roundname,rank,n,h,source,status]); fp.flush()
            log("結果:",status)
            if consecutive>=12:
                log("連続失敗上限。新規試験を停止し別段階へ。"); break
    try: batch(queue,"new",220)
    except (OSError,ValueError,sqlite3.Error,subprocess.SubprocessError) as e: log("新規検証の問題:",type(e).__name__,str(e)[:200])
    # Stability sampling of actual successes, not fake extra candidates.
    # Up to six rounds, separated by at least 45 minutes, within six hours.
    # Each stream is tested once per round; no automatic Kodi viewing claims.
    if success:
        for k in range(1,7):
            if time.monotonic()>=deadline: break
            if k>1:
                wake=min(deadline,time.monotonic()+45*60)
                log("次の安定性測定まで間隔を空けます。次回予定:",datetime.fromtimestamp(time.time()+max(0,wake-time.monotonic())).astimezone().isoformat(timespec="minutes"))
                while time.monotonic()<wake: time.sleep(min(60,max(0,wake-time.monotonic())))
                if time.monotonic()>=deadline: break
            # New round may retry a previously failing success; rate limits still apply.
            halted.clear(); failures.clear()
            rows=[("",n,u,"previous technical success") for n,u in success.items()]
            try: batch(rows,"stability"+str(k),len(rows))
            except (OSError,ValueError,sqlite3.Error,subprocess.SubprocessError) as e: log("安定性測定の問題:",type(e).__name__,str(e)[:200])
log("集計:",{"/".join(k):v for k,v in total.items()})
log("新規固定枠のデコード成功:",len(newgood),"試聴候補局合計:",len(success))
log("成功局:",", ".join(success))
log("保存先:",run)
log("=== 作業42 完了 ===")
