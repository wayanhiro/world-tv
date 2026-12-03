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
lock=(O/"finish47.lock").open("a")
try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError: raise SystemExit("作業47は既に実行中")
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
run=Path(tempfile.mkdtemp(prefix="finish47-",dir=D)); (O/"finish47-latest.txt").write_text(str(run)+"\n")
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

# Final practical TV package. Never modify active PVR settings or existing sources.
source=D/"33 Direct test"; prior=source/"46 TV START"
if not prior.is_dir(): raise SystemExit("作業46の試聴フォルダがありません")
dest=source/"47 WORLD TV"; dest.mkdir(exist_ok=True)
entries={}; audit=[]
def add(n,u,group,evidence):
    if not stream_ok(u) or not safehost(host(u)) or u in entries: return
    entries[u]=(n,group,evidence)
for p in sorted(prior.rglob("*.strm")):
    add(p.stem,p.read_text().strip(),"Existing public trials","46 public-source trial; availability/rights still subject to service terms")
# Ordinary provider-controlled web pages, not region-spoofing or token extraction.
pages=[
("日本","NHK WORLD-JAPAN","https://www3.nhk.or.jp/nhkworld/en/live_tv/"),
("日本","TVer","https://tver.jp/"),
("日本","NHK ONE","https://www.nhk.jp/"),
("日本","ABEMA","https://abema.tv/"),
("FAST","Plex 無料ライブTV","https://watch.plex.tv/ja/live-tv"),
("FAST","Pluto TV","https://pluto.tv/"),
("サーフ・車","FUEL TV+ 無料プレビュー","https://plus.fuel.tv/watch-live"),
("サーフ・車","Red Bull TV","https://www.redbull.com/int-en/tv"),
("サーフ・車","Top Gear 公式視聴案内","https://www.topgear.com/car-news/top-gear-tv/top-gear-tv-where-watch"),
("趣味","History Hit","https://www.historyhit.com/"),
("米国","ABC News Live","https://abcnews.com/Live"),
("米国","CBS News","https://www.cbsnews.com/live/"),
("米国","NBC News NOW","https://www.nbcnews.com/now"),
("米国","LiveNOW from FOX","https://www.livenowfox.com/live"),
("米国","FOX Weather","https://www.foxweather.com/"),
("米国","Scripps News","https://www.scrippsnews.com/live"),
("米国地方ニュース","KSBY NBC系列","https://www.ksby.com/live"),
("米国地方ニュース","KJRH NBC系列","https://www.kjrh.com/live"),
("米国地方ニュース","KGTV ABC系列","https://www.10news.com/live"),
("米国地方ニュース","KERO ABC系列","https://www.turnto23.com/live"),
("米国地方ニュース","KGUN ABC系列","https://www.kgun9.com/live"),
("米国地方ニュース","KMTV CBS系列","https://www.3newsnow.com/live"),
("米国地方ニュース","KSHB NBC系列","https://www.kshb.com/live"),
("米国地方ニュース","KDFW FOX系列","https://www.fox4news.com/live"),
("米国地方ニュース","KSAZ FOX系列","https://www.fox10phoenix.com/live"),
("米国地方ニュース","KRIV FOX系列","https://www.fox26houston.com/live"),
("米国地方ニュース","KCPQ FOX系列","https://www.fox13seattle.com/live"),
("米国地方ニュース","KSTU FOX系列","https://www.fox13now.com/live"),
("カナダ","CityNews Calgary","https://calgary.citynews.ca/video/"),
("カナダ","CityNews Edmonton","https://edmonton.citynews.ca/video/"),
("カナダ","CityNews Vancouver","https://vancouver.citynews.ca/video/"),
("英国・豪州","GB News","https://www.gbnews.com/"),
("英国・豪州","ABC News Australia","https://www.abc.net.au/news/"),
("フィリピン","GMA News","https://www.gmanetwork.com/news/"),
("フィリピン","PTV","https://ptvnews.ph/"),
("国際","France 24 English","https://www.france24.com/en/live"),
("国際","DW English","https://www.dw.com/en/live-tv/channel-english"),
("国際","Al Jazeera English","https://www.aljazeera.com/video/live/"),
("子供","PBS KIDS","https://www.pbssocal.org/pbs-kids-live-stream"),
]
# Fetch only explicit first-party URLs, with a pinned global IPv4, no redirects,
# no cookie, no browser execution, no DRM, no login, no hidden API.
def page_fetch(u,p):
    h=host(u)
    try:
        ips=sorted({r[4][0] for r in socket.getaddrinfo(h,443,socket.AF_INET,socket.SOCK_STREAM)})
        if not ips or any(not ipaddress.ip_address(x).is_global for x in ips): return "DNS review"
        z=subprocess.run(["curl","--noproxy","*","--proto","=https","--silent","--show-error","--connect-timeout","5","--max-time","14","--max-filesize","4000000","--resolve",h+":443:"+ips[0],"-w","%{http_code}",u,"-o",str(p)],capture_output=True,text=True,timeout=17)
        return z.stdout.strip() if z.returncode==0 else "connection/error"
    except (OSError,ValueError,subprocess.TimeoutExpired): return "connection/error"
# Require exact existing successful URL on an ordinary official watch page.
# A mere generic CDN hostname, a search result or a page HTTP 200 is not enough.
for i,(g,n,u) in enumerate(pages,1):
    p=run/("page-"+str(i)+".html")
    st=page_fetch(u,p); count=0
    if st=="200" and p.is_file():
        content=html.unescape(p.read_text(errors="replace")).replace(r"\/","/").replace(r"\u002F","/").replace(r"\u0026","&")
        for v,(label,stage) in passed.items():
            if v in entries or not stream_ok(v): continue
            if v not in content: continue
            pos=content.find(v)+len(v)
            if pos<len(content) and content[pos] not in '"\'<> \t\r\n\\': continue
            # The web page may refer to unrelated clips; label as a candidate,
            # not as a confirmed 24/7 service. Keep region and access conditions.
            add(n+" / official-page trial",v,g,"exact URL on official page: "+u)
            count+=1
    audit.append([g,n,u,st,count])
    log(f"公式入口 {i}/{len(pages)}",n,st,"既存URL一致",count)
    time.sleep(1)
with (run/"Official page audit.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["group","name","official page","HTTP diagnostic","exact URL matches"]); w.writerows(audit)
# Create a new optional local IPTV Simple playlist, and individual STRM files.
# Do not silently replace the old 11,462-channel PVR setup.
playlist=dest/"WORLD TV public trial.m3u"
files=[]
with playlist.open("w",encoding="utf-8") as f:
    f.write("#EXTM3U\n")
    for i,(u,(n,g,ev)) in enumerate(entries.items(),1):
        n=" ".join(n.split()).replace('"',"'"); g=g.replace('"',"'")
        f.write(f'#EXTINF:-1 tvg-id="worldtv47-{i}" group-title="{g}",{n}\n{u}\n')
        fn=f"{i:02d} "+re.sub(r'[\\/:*?"<>|\r\n]','_',n)[:100]+".strm"
        p=dest/fn; p.write_text(u+"\n",encoding="utf-8"); files.append((n,u,p))
# Kodi RPC: local only. No settings change, no enabling remote control.
# Real playback tests only if Kodi is currently idle and local RPC responds.
# Stop only our own playback; never interfere with existing viewing.
def rpc(method,params=None):
    req=json.dumps({"jsonrpc":"2.0","id":1,"method":method,"params":params or {}}).encode()
    with socket.create_connection(("127.0.0.1",9090),timeout=2) as sock:
        sock.settimeout(3); sock.sendall(req); buf=b""
        while len(buf)<1000000:
            piece=sock.recv(65536)
            if not piece: break
            buf+=piece
            try:
                v=json.loads(buf); return v.get("result") if "error" not in v else None
            except ValueError: pass
    return None
def active():
    r=rpc("Player.GetActivePlayers")
    if not isinstance(r,list): raise ValueError("active players unavailable")
    return r
def own(pid,u,p):
    item=rpc("Player.GetItem",{"playerid":pid,"properties":["file"]})
    f=(item or {}).get("item",{}).get("file","")
    return f in (str(p),u,p.as_uri())
def time_ms(v):
    return sum(int(v.get(k,0))*mul for k,mul in (("hours",3600000),("minutes",60000),("seconds",1000),("milliseconds",1)))
tested=[]; rpc_status=""
try:
    if rpc("JSONRPC.Ping")!="pong": raise ValueError("local RPC unavailable")
    if active(): rpc_status="Kodi使用中のため実再生試験省略"
    else:
        rpc_status="KodiローカルRPC利用可能"
        for i,(n,u,p) in enumerate(files[:20],1):
            if active(): log("別の再生中。Kodi試験終了"); break
            log("Kodi実再生試験",i,n)
            result=rpc("Player.Open",{"item":{"file":str(p)}})
            if result is None: tested.append([n,"open failed"]); continue
            pid=None; first=None; status="no player"
            until=time.monotonic()+25
            while time.monotonic()<until:
                time.sleep(2)
                a=active()
                if not a: continue
                v=next((x for x in a if x.get("type")=="video"),None)
                if not v: continue
                pid=v["playerid"]
                if not own(pid,u,p): status="playback identity unknown"; break
                props=rpc("Player.GetProperties",{"playerid":pid,"properties":["speed","time","currentaudiostream","currentvideostream"]}) or {}
                t=time_ms(props.get("time") or {})
                if first is None: first=t
                if props.get("speed")==1 and t>first+1000 and props.get("currentaudiostream") and props.get("currentvideostream"):
                    status="player clock advanced; audio/video streams present"; break
                status="player opened; not fully confirmed"
            if pid is not None and own(pid,u,p):
                rpc("Player.Stop",{"playerid":pid})
            tested.append([n,status]); log("Kodi試験結果:",status)
            if status=="playback identity unknown": break
            time.sleep(2)
except (OSError,ValueError,TypeError,KeyError) as exc:
    rpc_status="Kodi自動操作不可または中断: "+type(exc).__name__
with (run/"Kodi real player checks.csv").open("w",encoding="utf-8-sig",newline="") as f:
    w=csv.writer(f); w.writerow(["name","status"]); w.writerows(tested)
log(rpc_status,"試験件数",len(tested))
# TV-sized official entrance with keyboard navigation and saved favourites in this browser.
payload=json.dumps([[g,n,u,st] for g,n,u,st,_ in audit],ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
page='''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>WORLD TV</title><style>body{font:22px system-ui;background:#101b26;color:#f1f5fa;margin:24px}h1{margin:0 0 12px}button,input{font:inherit;padding:12px;border:1px solid #718ca4;border-radius:8px;color:white;background:#263a4d}a{color:#b7e0ff}#grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(275px,1fr));gap:12px;margin-top:16px}.tile{border:1px solid #587086;border-radius:10px;background:#263a4d;padding:12px;display:flex;gap:12px;align-items:center}.tile a{flex:1;text-decoration:none;color:white;padding:12px}small{display:block;color:#b9c9d9;font-size:15px}button:focus,a:focus,input:focus{outline:3px solid #fff}.star{font-size:24px}#q{max-width:55%}</style><h1>WORLD TV</h1><p>Kodi: Videos → Files → 33 Direct test → 47 WORLD TV</p><p>公式サイト・サービスから視聴。日本での再生可否、登録や課金条件は各サービスで確認。地方局のニュースは地上波全番組とは別。</p><input id="q" placeholder="検索"><button id="f">全局 / ★お気に入り</button><button id="export">お気に入り保存</button><div id="grid"></div><script>const DATA=__DATA__;let only=false,stars=[];try{stars=JSON.parse(localStorage.getItem("worldtv47stars")||"[]")}catch(e){}function draw(){let q=document.getElementById("q").value.toLowerCase();let b=document.getElementById("grid");b.replaceChildren();for(let r of DATA){if(!r.slice(0,2).join(" ").toLowerCase().includes(q)||only&&!stars.includes(r[2]))continue;let d=document.createElement("div");d.className="tile";let a=document.createElement("a");a.href=r[2];a.target="_blank";a.rel="noopener noreferrer";a.textContent=r[1];let sm=document.createElement("small");sm.textContent=r[0]+" | ページ確認 "+r[3]+"（再生未確認）";a.appendChild(sm);let s=document.createElement("button");s.className="star";s.textContent=stars.includes(r[2])?"★":"☆";s.onclick=()=>{stars=stars.includes(r[2])?stars.filter(x=>x!==r[2]):[...stars,r[2]];try{localStorage.setItem("worldtv47stars",JSON.stringify(stars))}catch(e){}draw()};d.append(a,s);b.appendChild(d)}}document.getElementById("q").oninput=draw;document.getElementById("f").onclick=()=>{only=!only;draw()};document.getElementById("export").onclick=()=>{let a=document.createElement("a");a.href=URL.createObjectURL(new Blob([JSON.stringify(DATA.filter(r=>stars.includes(r[2])),null,2)],{type:"application/json"}));a.download="WorldTV-favorites.json";a.click()};draw()</script>'''.replace("__DATA__",payload)
(H/"Desktop"/"WORLD TV 47.html").write_text(page,encoding="utf-8")
log("直接試聴ファイル・M3U登録数:",len(entries))
log("公式視聴入口:",len(pages),"HTTP200:",sum(r[3]=="200" for r in audit))
log("Kodi実再生の機械判定成功:",sum("clock advanced" in x[1] for x in tested))
log("Kodi用:",dest)
log("テレビ向け公式入口:",H/"Desktop"/"WORLD TV 47.html")
log("保存先:",run)
log("=== 作業47 完了 ===")
