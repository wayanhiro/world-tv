#!/usr/bin/env python3
"""Local, bounded discovery and decode test using World TV's guarded probe."""
import csv, re, subprocess, tempfile, sqlite3, time, sys
from pathlib import Path
from urllib.parse import urlsplit
from collections import defaultdict, Counter
home=Path.home()
app=home/".local/share/worldtv/WorldTV-1.2.0"
desktop=home/"Desktop/World TV"
ops=app.parent/"ops"
if not (desktop/"15 Priority shortlist.csv").is_file():
    raise SystemExit("固定希望リストが見つかりません")
with (desktop/"15 Priority shortlist.csv").open(encoding="utf-8-sig",newline="") as f:
    wanted=list(csv.DictReader(f))
if len(wanted)!=226: raise SystemExit("固定226枠の確認に失敗")
subprocess.run([sys.executable,"-m","worldtv","preflight"],cwd=app,check=True)
run=Path(tempfile.mkdtemp(prefix="direct35-",dir=desktop))
(ops/"direct35-latest.txt").write_text(str(run)+"\n")
db=run/"trial.sqlite3"
def norm(s): return re.sub(r"[^a-z0-9]","",s.lower())
# Explicit station and broadcaster-associated host pairs, not generic relays.
# These are discovery hints, not a claim of rights clearance or Japan availability.
rules=[
("jp","NHK WORLD-JAPAN","NHKWorldJapan.jp",("hls.nhkworld.jp","nhkwlive-ojp.akamaized.net")),
("jp","Weathernews","Weathernews.jp",("rch01e-alive-hls.akamaized.net",)),
("us","ABC News Live","ABCNewsLive.us",("abcnews-streams.akamaized.net","abcnews-livestreams.akamaized.net","abcnews.com")),
("us","CBS News","CBSNews.us",("cbsnstream.cbsnews.com","cbsnews.com")),
("us","CBS News","CBSNews24x7.us",("cbsnstream.cbsnews.com","cbsnews.com")),
("us","NBC News NOW","NBCNewsNow.us",("nbcnews.com","nbcnewsdigital-static.nbcuni.com")),
("us","LiveNOW from FOX","LiveNOWfromFOX.us",("livenowfox.com","fox.com","foxnews.com","foxweather.com")),
("us","FOX Weather","FOXWeather.us",("foxweather.com","fox.com")),
("us","PBS News","PBSNewsHour.us",("pbs.org",)),
("us","Bloomberg TV","BloombergTV.us",("bloomberg.com","bloomberg.tv")),
("us","Bloomberg Originals","BloombergOriginals.us",("bloomberg.com",)),
("us","NASA TV","NASATV.us",("nasa.gov","nasa-i.akamaihd.net")),
("us","C-SPAN","CSPAN.us",("c-span.org",)),
("au","ABC News Australia","ABCNews.au",("abc-news-dmd-streams-1.akamaized.net","abc.net.au")),
("au","Bloomberg TV Australia","BloombergTV.us",("bloomberg.com",)),
("gb","Sky News","SkyNews.uk",("sky.com","skynewsau-live.akamaized.net","skynews.akamaized.net")),
("gb","Sky News","SkyNews.gb",("sky.com","skynews.akamaized.net")),
("gb","GB News","GBNews.uk",("gbnews.com","gbnews.uk")),
("ca","CBC News","CBCNewsNetwork.ca",("cbc.ca","cbcnewshd-f.akamaihd.net")),
("ca","CityNews","CityNews.ca",("citynews.ca","citynewsregional.akamaized.net")),
("ca","CPAC","CPAC.ca",("cpac.ca",)),
("de","DW English","DWEnglish.de",("dwamdstream102.akamaized.net","dw.com")),
("de","DW English","DeutscheWelleEnglish.de",("dwamdstream102.akamaized.net","dw.com")),
("fr","France 24 English","France24English.fr",("live.france24.com","france24.com")),
("qa","Al Jazeera English","AlJazeeraEnglish.qa",("getaj.net","aljazeera.com")),
("sg","CNA","CNA.sg",("channelnewsasia.com","mediacorp.sg")),
("ph","GMA News","GMANewsTV.ph",("gmanetwork.com",)),
("ph","PTV","PTV4.ph",("ptvnews.ph","ptv.ph")),
("es","RTVE 24h","24h.es",("rtve.es",)),
("es","RTVE 24h","Canal24Horas.es",("rtve.es",)),
("at","Red Bull TV","RedBullTV.at",("redbull.com","redbull.tv")),
]
rulemap=defaultdict(list)
for c,n,i,hosts in rules: rulemap[(c,i.casefold())].append((n,hosts))
def valid(url,hosts):
    try:
        u=urlsplit(url)
        return (u.scheme=="https" and u.netloc==u.hostname and not u.query and not u.fragment and
          u.path.lower().endswith(".m3u8") and any(u.hostname==h or u.hostname.endswith("."+h) for h in hosts))
    except (ValueError,AttributeError): return False
candidates=[]; seen=set(); per=Counter()
def add(name,url,source):
    if url in seen or per[name]>=3: return
    seen.add(url); per[name]+=1
    candidates.append((name,url,source))
# Preserve and explicitly retest the successful NHK and failed DW paths.
old=desktop/"33 Direct test"
print("旧NHKファイル:",(old/"NHK WORLD-JAPAN.strm").is_file(),flush=True)
for p in sorted(old.glob("*.strm")): print("旧試聴ファイル:",p.name,flush=True)
for n,hosts in [("NHK WORLD-JAPAN",("hls.nhkworld.jp",)),("DW English",("dwamdstream102.akamaized.net","dw.com"))]:
    p=old/(n+".strm")
    if p.is_file():
        u=p.read_text().strip()
        if valid(u,hosts): add(n,u,"existing direct test")
for c in dict.fromkeys(r[0] for r in rules):
    p=run/(c+".source.m3u")
    url="https://raw.githubusercontent.com/iptv-org/iptv/master/streams/"+c+".m3u"
    rc=subprocess.run(["curl","--proto","=https","--fail","--silent","--show-error","--connect-timeout","8","--max-time","20","--max-filesize","4000000",url,"-o",str(p)]).returncode
    if rc: print("カタログ取得失敗:",c,flush=True); continue
    info=None
    for line in p.read_text(errors="replace").splitlines():
        line=line.strip()
        if line.startswith("#EXTINF"):
            m=re.search(r'tvg-id="([^"]*)"',line)
            info=(m.group(1).split("@")[0].casefold(),line) if m else None
        elif line and not line.startswith("#"):
            if info and not re.search(r"geo.?block|subscription|pay.per.view|drm",info[1],re.I):
                for name,hosts in rulemap.get((c,info[0]),[]):
                    if valid(line,hosts): add(name,line,c+" catalog")
            info=None
# Fair ordering: first candidate for each station, then alternatives.
groups=defaultdict(list)
for row in candidates: groups[row[0]].append(row)
ordered=[rows[k] for k in range(3) for rows in groups.values() if len(rows)>k][:60]
print("候補局:",len(groups),"候補URL:",len(ordered),flush=True)
if not ordered: raise SystemExit("候補なし。既存設定変更なし。")
m3u=run/"candidates.m3u"
lookup={}
with m3u.open("w",encoding="utf-8") as f:
    f.write("#EXTM3U\n")
    for i,(n,u,s) in enumerate(ordered,1):
        title=f"WT35_{i:03d}"
        lookup[title]=(n,u,s)
        f.write(f'#EXTINF:-1 tvg-id="{title}",{title}\n{u}\n')
def cli(*args,**kw):
    return subprocess.run([sys.executable,"-m","worldtv","--db",str(db),*args],cwd=app,**kw)
cli("import-m3u",str(m3u),"--source","public-catalog-candidate",check=True)
export=run/"map.csv"
cli("export-csv",str(export),check=True)
with export.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
mapped={}
for r in rows:
    title=r.get("name","")
    if title in lookup: mapped[title]=r["stream_id"]
if len(mapped)!=len(lookup): raise SystemExit("候補IDの照合不一致。試験は開始しません。")
report=run/"results.csv"
results=[]
start=time.monotonic()
with report.open("w",encoding="utf-8",newline="") as f:
    w=csv.writer(f); w.writerow(["name","source","stream_id","technical_status","scope"]); f.flush()
    for index,(title,(n,u,s)) in enumerate(lookup.items(),1):
        if time.monotonic()-start>90*60: print("時間上限",flush=True); break
        sid=mapped[title]
        print(f"[{index}/{len(lookup)}] {n}",flush=True)
        try:
            cp=cli("probe","--retry","--stream-id",str(sid),"--limit","1","--confirm-isolation",timeout=65,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            with sqlite3.connect(db) as con:
                status=con.execute("SELECT status FROM checks WHERE stream_id=? ORDER BY rowid DESC LIMIT 1",(sid,)).fetchone()
            status=str(status[0]) if status else "no_result"
        except subprocess.TimeoutExpired: status="timeout"
        scope="shortlist" if any(norm(r["name"])==norm(n) for r in wanted) else "related_public_candidate"
        w.writerow([n,s,sid,status,scope]); f.flush()
        results.append((n,u,status))
        print("  結果:",status,flush=True)
        time.sleep(3)
    # No original configuration or regular playlist is changed.
    print("結果集計:",dict(Counter(r[2] for r in results)),flush=True)
    print("デコード成功局:",", ".join(dict.fromkeys(n for n,u,s in results if s=="success")) or "なし",flush=True)
print("結果保存先:",report,flush=True)
print("=== 作業35 完了 ===",flush=True)
