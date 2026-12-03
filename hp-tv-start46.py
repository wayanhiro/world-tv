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
lock=(O/"tv46.lock").open("a")
try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError: raise SystemExit("作業46は既に実行中")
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
run=Path(tempfile.mkdtemp(prefix="tv46-",dir=D)); (O/"tv46-latest.txt").write_text(str(run)+"\n")
trial=run/"Kodi trial"; trial.mkdir()
started=time.monotonic(); deadline=started+2*3600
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

# Merge the actual successful URLs, not label counts. No source URLs printed.
seen=set(); passed={}
def remember(u,label,stage):
    if stream_ok(u) and safehost(host(u)):
        passed.setdefault(u,(label,stage))
for stage in ("direct35","direct36","ready37"):
    try: seen.update(m3u_urls(pointer(stage)/"candidates.m3u"))
    except OSError: pass
for p in (base/"Kodi trial").glob("*.strm"):
    remember(p.read_text().strip(),p.stem,"42")
for stage,filename in (("night42","new.m3u"),("active43","candidates.m3u"),("focus44","candidates.m3u")):
    p=pointer(stage); urls=m3u_urls(p/filename); rows=read(p/"results.csv")
    if stage=="night42": rows=[r for r in rows if r["round"]=="new"]
    if len(urls)!=len(rows):
        log("照合長さ不一致",stage,len(urls),len(rows)); continue
    for u,r in zip(urls,rows):
        status=r["status"]
        if status not in ("alternate_not_needed","host_failure_limit"): seen.add(u)
        if status=="success": remember(u,r.get("indexed station/feed") or r.get("name") or "",stage)
seen.update(passed)
def display(u,label):
    ms=M.get(u,[])
    ids={(str(m.get("channel") or ""),str(m.get("feed") or "")) for m in ms}
    if len(ids)!=1: return ("","",label,"","", "metadata ambiguous" if ids else "metadata absent")
    c,f=meta(ms[0]); ct=country(c); n=c.get("name") or label; fn=f.get("name") or ms[0].get("feed") or ""
    langs=sorted(set((f.get("languages") or [])+(c.get("languages") or [])))
    w=c.get("website") or ""
    return (ct,str(ms[0].get("channel") or ""),str(n),str(fn),",".join(langs),"owner domain lead" if owner_match(host(u),w) else "third-party delivery lead")
def key(u,label):
    ct,cid,n,fn,_,_=display(u,label)
    return (ct,cid or norm(n),norm(fn))
grouped=defaultdict(list)
for u,(n,stage) in passed.items(): grouped[key(u,n)].append((u,n,stage))
log("成功URL重複除去:",len(passed),"索引上の局・フィード:",len(grouped))

# A launch point for the television, not another copy of the same probe queue.
# Only expose a direct trial when the URL is an existing public-source trial
# or the indexed station and the independently identified official domain agree.
source=D/"33 Direct test"
if not source.is_dir(): raise SystemExit("既存Kodi動画ソースが見つかりません")
dest=source/"46 TV START"; dest.mkdir(exist_ok=True)
existing=source/"44 Public TV trial"
known={
 "nhkworldjapan":("nhk.or.jp","hls.nhkworld.jp"),
 "france24":("france24.com","france24.fr"),
 "dw":("dw.com",),
 "abcnews":("abc.net.au",),
 "cbsnews247":("cbsnews.com",),
 "foxweather":("foxweather.com","fox.com"),
 "gbnews":("gbnews.com",),
 "redbulltv":("redbull.com","redbull.tv"),
 "bloombergoriginals":("bloomberg.com",),
 "citynewscalgary":("citynews.ca",),
 "citynewsedmonton":("citynews.ca",),
 "citynewsvancouver":("citynews.ca",),
 "pbskids":("pbskids.org","pbs.org","pbssocal.org"),
 "livenowfromfox":("livenowfox.com","fox.com"),
 "fuel tv":("fuel.tv",),
 "historyhit":("historyhit.com",),
}
# The official first-party domain must match the actual media address.
# A generic CDN or catalogue association alone is not sufficient.
known={norm(k):v for k,v in known.items()}
pay=re.compile(r"\b(hbo|cinemax|espn|dazn|sky sports|premier sports|digi sport|prima sport|discovery channel|disney channel|nickelodeon|cartoon network)\b",re.I)
used=set(); copied=[]; new=[]
def put(folder,n,u):
    if u in used: return False
    folder.mkdir(exist_ok=True)
    fname=re.sub(r'[\\/:*?"<>|\r\n]','_',n)[:110]+".strm"
    p=folder/fname
    if p.exists() and p.read_text().strip()!=u:
        return False
    if not p.exists(): p.write_text(u+"\n",encoding="utf-8")
    used.add(u); return True
for p in sorted(existing.glob("*.strm")):
    u=p.read_text().strip()
    if stream_ok(u) and safehost(host(u)) and put(dest/"01 Existing public trials",p.stem,u):
        copied.append(p.stem)
for k,items in sorted(grouped.items()):
    for u,label,stage in items:
        ct,cid,n,fn,langs,ev=display(u,label)
        ds=known.get(norm(n),())
        if not cid or not ds or pay.search(n) or not all(metadata_allowed(m) for m in M.get(u,[])): continue
        if not any(suffix(host(u),d) for d in ds): continue
        # ABC Australia and US ABC News must not be conflated.
        if norm(n)=="abcnews" and ct!="AU": continue
        if put(dest/"02 First-party source trials",(ct+" "+n+(" "+fn if fn and norm(fn)!=norm(n) else "")).strip(),u):
            new.append((ct,n,fn,host(u)))
            break
# A large, local homepage for TV operation. Official web entry points retain
# normal player, advertising, regional availability and access requirements.
links=[
 ("日本","TVer 民放公式","https://tver.jp/","リアルタイム配信は番組・時間による"),
 ("日本","NHK ONE","https://www.nhk.jp/","利用条件あり"),
 ("日本","ABEMA","https://abema.tv/","無料・有料番組あり"),
 ("日本","NHK WORLD-JAPAN","https://www3.nhk.or.jp/nhkworld/en/live_tv/","英語の国際放送"),
 ("日本","Plex 無料ライブTV","https://www.plex.tv/ja/live-tv-channels/","日本向けの提供局"),
 ("趣味","FUEL TV+","https://plus.fuel.tv/watch-live","公式プレビュー・有料サービスの条件あり"),
 ("趣味","Top Gear","https://www.topgear.com/car-news/top-gear-tv/top-gear-tv-where-watch","公式視聴案内"),
 ("趣味","Red Bull TV","https://www.redbull.com/int-en/tv","公式動画・ライブイベント"),
 ("趣味","PBS KIDS","https://www.pbssocal.org/pbs-kids-live-stream","地域制限の可能性"),
 ("趣味","History Hit","https://www.historyhit.com/","公式サービス・有料コンテンツあり"),
 ("米国","CBS News","https://www.cbsnews.com/live/","ニュース"),
 ("米国","ABC News Live","https://abcnews.com/Live","ニュース"),
 ("米国","NBC News NOW","https://www.nbcnews.com/now","ニュース"),
 ("米国","LiveNOW from FOX","https://www.livenowfox.com/live","ニュース"),
 ("米国","FOX Weather","https://www.foxweather.com/","天気"),
 ("米国","KSBY","https://www.ksby.com/live","NBC系列局のローカルニュース"),
 ("米国","KATC / Acadiana News First","https://www.acadiananewsfirst.com/livestream/","地元ニュース。ネットワーク全番組とは別"),
 ("カナダ","CityNews Calgary","https://calgary.citynews.ca/video/","24時間ニュース"),
 ("カナダ","CityNews Edmonton","https://edmonton.citynews.ca/video/","24時間ニュース"),
 ("カナダ","CityNews Vancouver","https://vancouver.citynews.ca/video/","24時間ニュース"),
 ("英国・豪州・フィリピン","GB News","https://www.gbnews.com/","公式サイト"),
 ("英国・豪州・フィリピン","ABC Australia","https://www.abc.net.au/news/","公式ニュース"),
 ("英国・豪州・フィリピン","GMA News","https://www.gmanetwork.com/news/","公式ニュース"),
 ("英国・豪州・フィリピン","PTV","https://ptvnews.ph/","公式ニュース"),
 ("国際","France 24","https://www.france24.com/en/live","英語ライブ"),
 ("国際","DW","https://www.dw.com/en/live-tv/channel-english","英語ライブ"),
 ("国際","Al Jazeera","https://www.aljazeera.com/video/live/","英語ライブ"),
 ("FAST","Pluto TV","https://pluto.tv/","日本での視聴可否未確認"),
]
def e(s): return html.escape(str(s),quote=True)
groups=defaultdict(list)
for g,n,u,note in links: groups[g].append((n,u,note))
sections="".join("<h2>"+e(g)+"</h2><div class='grid'>"+"".join("<a class='tile' href='"+e(u)+"' target='_blank' rel='noopener noreferrer'><b>"+e(n)+"</b><small>"+e(note)+"</small></a>" for n,u,note in rows)+"</div>" for g,rows in groups.items())
report=pointer("ready45")/"TV index.html"
page='''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>WORLD TV START</title>
<style>body{font:20px system-ui;background:#14202b;color:#ecf1f6;margin:30px}h1{font-size:38px}h2{font-size:24px;margin-top:32px}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(250px,1fr));gap:12px}.tile{display:block;text-decoration:none;color:#fff;border:1px solid #62798d;background:#263a4c;border-radius:12px;padding:20px;min-height:65px}.tile:focus,.tile:hover{outline:3px solid #fff}small{display:block;color:#bfd3e4;font-size:15px;margin-top:7px}a{color:#a5d5ff}</style>
<h1>WORLD TV START</h1><p>Kodiで見る：Videos → Files → 33 Direct test → 46 TV START</p><p>既存のTVメニューも維持しています。局名は索引情報、技術成功は視聴保証ではありません。公式ページでは各サービスの条件に従います。ログイン・課金・地域制限がある場合は無理に進まないでください。</p>'''+("<p><a href='"+e(report.as_uri())+"'>技術成功候補の全台帳（96局・フィード、配信元未確認含む）</a></p>" if report.is_file() else "")+sections
homepage=D/"START TV 46.html"
homepage.write_text(page,encoding="utf-8")
(H/"Desktop"/"WORLD TV START.html").write_text(page,encoding="utf-8")
with (run/"First party direct trials.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["country","station","feed","host"]); w.writerows(new)
# Read-only current display/audio check. HDMI target is not attached yet.
for args in (["xrandr","--current"],["pactl","list","short","sinks"]):
    try:
        p=subprocess.run(args,capture_output=True,text=True,timeout=8)
        log("表示・音声情報",args[0]); print(p.stdout[:3000],flush=True)
    except (OSError,subprocess.TimeoutExpired): log("診断不可",args[0])
log("既存試聴候補:",len(copied),"新規第一者ドメイン一致:",len(new))
log("新規候補:",", ".join(n+" "+fn for _,n,fn,_ in new))
log("公式視聴入口:",len(links))
log("テレビ開始ページ:",homepage)
log("Kodi試聴フォルダ:",dest)
log("保存先:",run)
log("=== 作業46 完了 ===")
