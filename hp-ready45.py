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
lock=(O/"ready45.lock").open("a")
try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError: raise SystemExit("作業45は既に実行中")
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
run=Path(tempfile.mkdtemp(prefix="ready45-",dir=D)); (O/"ready45-latest.txt").write_text(str(run)+"\n")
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
# Prepare a local, searchable summary. A technical success is not a rights
# approval or evidence that an affiliate carries all network programmes.
def info():
    rows=[]
    for k,items in sorted(grouped.items()):
        u,n,stage=items[0]; ct,cid,name,fn,langs,ev=display(u,n)
        if not cid: name=n
        rows.append([ct,name,fn,langs,len(items),ev,cid,",".join(sorted({st for _,_,st in items}))])
    return rows
def save_reports():
    rows=info()
    with (run/"Technical successes grouped.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f); w.writerow(["country","indexed station","feed","languages","successful URLs","source lead","station ID","stages"]); w.writerows(rows)
    # Web links point only to ordinary official-site leads; no raw stream addresses.
    entries=[]
    for ct,n,fn,langs,count,ev,cid,st in rows:
        c=C.get(cid.casefold(),{}); website=str(c.get("website") or "")
        try:
            p=urlsplit(website)
            if p.scheme!="https" or not p.hostname or p.username or p.password or p.port not in (None,443) or not safehost(p.hostname): website=""
        except ValueError: website=""
        entries.append([ct,n,fn,langs,count,ev,website])
    payload=json.dumps(entries,ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    page='''<!doctype html><meta charset="utf-8"><title>World TV 選局台帳</title><style>body{font:17px system-ui;background:#17222e;color:#edf4fa;margin:24px}input{font:inherit;padding:10px;width:65%}table{border-collapse:collapse;width:100%}td,th{padding:10px;text-align:left;border-bottom:1px solid #526477}a{color:#a7d5ff}</style><h1>World TV 技術成功候補</h1><p>配信元・地域・実際の番組・日本での利用条件は確認が必要です。同一局の別URLはまとめています。公式サイト欄は索引の参考情報であり、視聴可能とは限りません。</p><input id="q" placeholder="FUEL TV, Top Gear, ABC など"><span id="count"></span><table><thead><tr><th>国</th><th>局名</th><th>フィード</th><th>言語</th><th>成功URL数</th><th>出所</th><th>公式サイト候補</th></tr></thead><tbody id="body"></tbody></table><script>const DATA=__DATA__;function draw(){let q=document.getElementById("q").value.toLowerCase();let a=DATA.filter(r=>r.slice(0,6).join(" ").toLowerCase().includes(q));document.getElementById("count").textContent=a.length+" 件";let b=document.getElementById("body");b.replaceChildren();for(let r of a){let tr=document.createElement("tr");for(let v of r.slice(0,6)){let td=document.createElement("td");td.textContent=v;tr.appendChild(td)}let td=document.createElement("td");if(r[6]){let l=document.createElement("a");l.href=r[6];l.textContent="サイト";l.rel="noreferrer noopener";l.target="_blank";td.appendChild(l)}tr.appendChild(td);b.appendChild(tr)}}document.getElementById("q").oninput=draw;draw()</script>'''.replace("__DATA__",payload)
    (run/"TV index.html").write_text(page,encoding="utf-8")
    (D/"START TV 45.html").write_text(page,encoding="utf-8")
save_reports()
# Preserve the nine previously prepared public-source trials, already reachable
# from the existing Kodi Videos source. Do not replace PVR or add unreviewed URLs.
public_folder=D/"33 Direct test"/"44 Public TV trial"
log("既存のKodi試聴フォルダ:",public_folder)
log("試聴ファイル数:",len(list(public_folder.glob("*.strm"))))
# Focus on unrepresented wanted stations and exact programme FAST titles.
targets={"US","GB","JP","PH","CA","AU"}
desired=defaultdict(set)
for rank,r in R.items(): desired[(country({"country":r.get("representative_country")}),norm(r["name"]))].add(rank)
covered={(k[0],k[1]) for k in grouped}
providers=("pluto.tv","plex.tv","samsungtvplus.com","rakuten.tv","xumo.com","xumo.tv")
program=re.compile(r"\b(catfish|jersey shore|teen mom|ridiculousness|the hills|dating|fuel tv|surfing|surf channel|top gear|motortrend|motorvision|mavtv|classic cars?|car restoration|bbc earth|documentary\+?|history hit|pbs nature|pbs kids|filmrise|classic tv|comedy central)\b",re.I)
pay=re.compile(r"\b(hbo|cinemax|espn|dazn|sky sports|premier sports|digi sport|prima sport|discovery channel|disney channel|nickelodeon|cartoon network)\b",re.I)
network=re.compile(r"\b(abc|cbs|nbc|fox|pbs|the cw|ion|bbc|itv|channel 4|channel 5|cbc|ctv|global news|citynews|sbs|gma|ptv|tv5|nhk)\b",re.I)
foreign=re.compile(r"\b(arabic|persian|pashto|urdu|hindi|punjabi|russian|mandarin|chinese|turkish|espanol|spanish|farsi|bengali)\b",re.I)
q=[]; picked=set(); reasons=Counter()
for m in streams:
    u=str(m.get("url") or ""); h=host(u)
    if u in seen or u in picked or not stream_ok(u) or not safehost(h) or not metadata_allowed(m): continue
    c,f=meta(m); ct=country(c); cid=str(m.get("channel") or "")
    n=str(c.get("name") or ""); fn=str(f.get("name") or m.get("feed") or "")
    if not n or not cid or restricted(n+" "+fn) or c.get("is_nsfw") or pay.search(n) or foreign.search(n): continue
    langs=" ".join((f.get("languages") or [])+(c.get("languages") or [])).casefold()
    english=bool(re.search(r"\b(eng|en|english|jpn|ja|japanese|tgl|fil|tagalog|filipino)\b",langs))
    if langs and not english: continue
    owner=owner_match(h,c.get("website") or "")
    provider=any(suffix(h,x) for x in providers)
    professional=any(suffix(h,x) for x in cdn)
    ranks=set()
    for a in [n]+(c.get("alt_names") or []): ranks.update(desired.get((ct,norm(a)),()))
    already=(ct,cid) in covered
    if already and (ct,cid,norm(fn)) in grouped: continue
    if ranks and not already and (owner or provider or (professional and (program.search(n) or network.search(n)))): priority=0; why="wanted missing / attributable public lead"
    elif program.search(n+" "+fn) and (ct in targets or english) and (owner or provider or professional): priority=1; why="specific programme / delivery lead"
    elif ct in ("JP","PH") and owner and ("general" in (c.get("categories") or []) or network.search(n)): priority=2; why="Japan or Philippines first-party public lead"
    elif ct in targets and network.search(n) and not already and (owner or professional): priority=3; why="unrepresented target network / delivery lead"
    elif provider and english and not already and "news" not in (c.get("categories") or []): priority=4; why="English public FAST platform lead"
    else: continue
    q.append((priority,n,fn,u,ct,cid,why)); picked.add(u); reasons[why]+=1
# No more than three URLs per station; prioritize new programmes over duplicates.
buckets=defaultdict(list)
for r in sorted(q,key=lambda r:(r[0],r[4],r[1],r[2])): buckets[(r[0],r[5])].append(r)
keys=sorted(buckets)
q=[buckets[k][i] for i in range(3) for k in keys if len(buckets[k])>i][:150]
log("追加候補:",len(q),dict(reasons))
counts=Counter(); newgood=0; failures=Counter(); consecutive=0
if q:
    db=run/"new.sqlite3"; lookup={}
    with (run/"candidates.m3u").open("w",encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for i,r in enumerate(q,1):
            t=f"WT45_{i:03d}"; lookup[t]=r
            f.write(f'#EXTINF:-1 tvg-id="{t}",{t}\n{r[3]}\n')
    cli(db,"import-m3u",str(run/"candidates.m3u"),"--source","public-tv-priority-lead",check=True)
    cli(db,"export-csv",str(run/"map.csv"),check=True)
    ids={r["name"]:r["stream_id"] for r in read(run/"map.csv") if r["name"] in lookup}
    if len(ids)!=len(lookup): raise SystemExit("ID照合不一致")
    with (run/"results.csv").open("w",encoding="utf-8",newline="") as fp:
        w=csv.writer(fp); w.writerow(["time","country","station","feed","host","reason","status"]); fp.flush()
        for i,(t,r) in enumerate(lookup.items(),1):
            if time.monotonic()>=deadline: log("時間上限"); break
            _,n,fn,u,ct,cid,why=r; h=host(u)
            if failures[h]>=3: status="host_failure_limit"
            elif (ct,cid,norm(fn)) in grouped: status="alternate_not_needed"
            else:
                log(f"[{i}/{len(q)}]",ct,n,fn)
                try:
                    cli(db,"probe","--retry","--stream-id",str(ids[t]),"--limit","1","--confirm-isolation",timeout=65,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    with sqlite3.connect(db) as con: z=con.execute("SELECT status FROM checks WHERE stream_id=? ORDER BY rowid DESC LIMIT 1",(ids[t],)).fetchone()
                    status=str(z[0]) if z else "no_result"
                except subprocess.TimeoutExpired: status="timeout"
                if status=="success":
                    newgood+=1; consecutive=0; failures[h]=0
                    remember(u,n,"ready45"); grouped[key(u,n)].append((u,n,"ready45")); save_reports()
                else: consecutive+=1; failures[h]+=1
                time.sleep(3)
            counts[status]+=1; w.writerow([now(),ct,n,fn,h,why,status]); fp.flush()
            log("結果:",status)
            if consecutive>=15: log("連続失敗上限"); break
save_reports()
log("追加検証結果:",dict(counts))
log("追加成功URL:",newgood,"成功URL累計:",len(passed),"局・フィード単位:",len(grouped))
log("選局台帳:",D/"START TV 45.html")
log("保存先:",run)
log("=== 作業45 完了 ===")
