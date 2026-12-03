# HP COMMAND BOARD

更新：2026-12-03 / 作業14 改訂版 — 全カタログ分析とテレビ準備の一括処理

作業13が終了してプロンプトが戻っているなら、そのターミナルで下の1ブロックを実行してください。停止した古い24時間試験は再開しません。Kodiは停止したままにします。専用有線LANの隔離を維持します。重要アカウントへのログイン、ネットワーク設定の変更、sudoは不要です。

今回の処理は全カタログの整理、既存結果の回収、公式ページへのHTTP接続確認（最大4並列）、既知の放送事業者との照合候補の技術試験（既存ヘルパーで逐次）、結果の集計をまとめて行います。配信試験は同じDBへの並列起動をしません。公式ページの接続確認は動画再生ではありません。ABC iviewのコンテンツは公式プレーヤーで視聴します。利用条件の確認が取れていない配信は通常視聴リストに自動登録しません。

```bash
cd ~/.local/share/worldtv/WorldTV-1.2.0 &&
python3 -m worldtv preflight &&
cat > /tmp/worldtv_batch14.py <<'PY'
import csv
import html
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict, deque
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit
import fcntl

app = Path.cwd()
ops = app.parent / "ops"
db = app / "tv.sqlite3"
desktop = Path.home() / "Desktop" / "World TV"
desktop.mkdir(exist_ok=True)
run = Path(tempfile.mkdtemp(prefix="batch14-", dir=desktop))
(ops / "batch14-latest.txt").write_text(str(run)+"\n", encoding="utf-8")
def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))
def clean(s):
    return " ".join(str(s or "").split())
def cell(s):
    s=clean(s)
    return "'"+s if s.startswith(("=","+","-","@")) else s
def save(p,headers,rows):
    with p.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f)
        w.writerow(headers)
        w.writerows([cell(v) for v in row] for row in rows)
def cmd(*args):
    return [sys.executable,"-m","worldtv","--db",str(db),*map(str,args)]

# Stop before any work if an earlier repeat job still holds the lock.
with (app/".worldtv-24h.lock").open("a") as lock:
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("Previous test still running. Do not start a second test.")
    fcntl.flock(lock,fcntl.LOCK_UN)

# Metadata and all prior technical outcomes, including interrupted runs.
catalog=run/"catalog-private.csv"
subprocess.run(cmd("export-csv",catalog),check=True)
rows=read(catalog)
if not rows or not {"stream_id","name","country"}.issubset(rows[0]):
    sys.exit("Unexpected catalog schema. No media tests started.")
past=defaultdict(Counter)
for p in sorted(ops.glob("*/results/checks.csv")):
    try:
        for r in read(p):
            sid=r.get("stream_id","")
            s=r.get("status","")
            if sid and s: past[sid][s]+=1
    except (OSError,csv.Error):
        print("Skipped unreadable historical file",p.parent.parent.name)
for r in rows:
    sid=r.get("stream_id","")
    state=r.get("status","")
    if state and state not in ("unverified","unchecked","pending","unknown",""):
        if not past[sid]: past[sid][state]+=1

brand=re.compile(r"\b(ABC|CBS|NBC|FOX|CNN|MSNBC|CNBC|ESPN|MTV|Discovery|History|National Geographic|Disney|HBO|AMC|FX|TLC|Cartoon Network|Nickelodeon|BBC|Sky News|Bloomberg|PBS|Pluto|Plex|DAZN|Hallmark|Food Network|HGTV|Comedy Central|Paramount|Universal|A&E)\b",re.I)
def priority(r):
    c=r.get("country","").upper()
    n=r.get("name","")
    l=r.get("language","").casefold()
    en=bool(re.search(r"\b(en|eng|english)\b",l))
    ja=bool(re.search(r"\b(ja|jpn|japanese)\b",l))
    tl=bool(re.search(r"\b(tl|tgl|fil|tagalog|filipino)\b",l))
    if c=="ID": return 65
    if c=="US": return 0 if brand.search(n) else 10
    if c=="JP" or ja: return 5
    if c=="PH" or tl: return 15
    if c in ("GB","AU","CA","NZ","IE") or en: return 20 if brand.search(n) else 25
    return 45 if brand.search(n) else 80
def parsed(r):
    try:
        u=urlsplit(r.get("url") or r.get("stream_url") or "")
        if u.scheme not in ("http","https") or not u.hostname or u.port not in (None,80,443) or u.username is not None or u.password is not None or u.query or u.fragment:
            return None
        return u
    except ValueError:
        return None
def blocked(r):
    n=r.get("name","").casefold()
    return any(x in n for x in ("geo-blocked","geoblocked","geo blocked","subscription","pay-per-view","drm")) or r.get("rights_status") not in ("confirmed","unreviewed") or r.get("contract_status") not in ("public","unreviewed") or r.get("safety_status") not in ("reviewed","unreviewed")
def reviewed(r):
    return (r.get("rights_status"),r.get("contract_status"),r.get("safety_status"))==("confirmed","public","reviewed")
def group(r,u):
    n=r.get("name","").casefold()
    h=u.hostname
    c=r.get("country","").upper()
    if c=="US" and n.startswith("cbs news") and (h=="cbsnews.com" or h.endswith(".cbsnews.com")): return "CBS News"
    if c=="US" and n.startswith("abc news live") and (h=="abcnews.com" or h.endswith(".abcnews.com") or h=="abcnewsstream-f.akamaihd.net"): return "ABC US"
    if c=="US" and n.startswith("nbc news now") and (h=="nbcnews.com" or h.endswith(".nbcnews.com")): return "NBC News NOW"
    if n.startswith("nhk world-japan") and h in ("nhkworld.webcdn.stream.ne.jp","nhkworld-tv.akamaized.net"): return "NHK WORLD"
    if c=="AU" and "abc news" in n and h=="abc-news-dmd-streams-1.akamaized.net": return "ABC AU"
    if c=="CA" and n.startswith("citynews") and h=="citynewsregional.akamaized.net": return "CityNews"
    if c=="GB" and n.startswith("sky news") and h.endswith(".sky.com"): return "Sky News"
    if c=="PH" and n.startswith(("gma news","gma integrated news")) and h.endswith(".gmanetwork.com"): return "GMA"
    if c=="PH" and n.startswith(("abs-cbn news","anc")) and h.endswith(".abs-cbn.com"): return "ABS-CBN"
    if n.startswith("france 24") and h=="live.france24.com": return "France24"
    if c=="ES" and n.startswith("24 horas") and h=="rtvelivestream.rtve.es": return "RTVE 24h"
    if c=="IT" and n.startswith("peer tv") and h=="iptv.peer.biz": return "Peer TV"
    if n.startswith("al jazeera english") and h.endswith(".aljazeera.com"): return "Al Jazeera"
    extra = [
        ("NHK WORLD",r"nhk world.japan|nhk world tv",("nhkworld.jp","nhk.or.jp","nhkwlive-ojp.akamaized.net","nhkwlive-xjp.akamaized.net")),
        ("FOX Local",r"fox.*(news|local)|livenow",("fox.com","livenowfox.com","foxla.com","fox5ny.com","fox5atlanta.com","fox26houston.com","fox10phoenix.com","fox13seattle.com","fox32chicago.com","fox2detroit.com","fox4news.com")),
        ("Scripps News",r"scripps news|newsy",("scrippsnews.com","newsy.com")),
        ("PBS News",r"pbs news|newshour",("pbs.org",)),
        ("NASA",r"nasa",("nasa.gov",)),
        ("Shop Channel",r"shop channel|ショップチャンネル",("shopch.jp",)),
        ("Weathernews",r"weathernews|ウェザーニュース",("weathernews.jp",)),
        ("PTV Philippines",r"\\bptv\\b|people.s television",("ptvnews.ph",)),
        ("GB News",r"gb news",("gbnews.com",)),
        ("DW",r"\\bdw\\b|deutsche welle",("dw.com","dwamdstream103.akamaized.net")),
        ("Euronews",r"euronews",("euronews.com",)),
        ("CNA",r"\\bcna\\b|channel newsasia",("channelnewsasia.com","mediacorp.sg")),
        ("Arirang",r"arirang",("arirang.com","arirang.co.kr")),
        ("TaiwanPlus",r"taiwan\\s*plus",("taiwanplus.com",)),
        ("TRT World",r"trt world",("trtworld.com",)),
        ("WION",r"\\bwion\\b",("wionews.com",)),
        ("Global News",r"global news",("globalnews.ca",)),
        ("Red Bull TV",r"red bull",("redbull.com","redbull.tv")),
        ("World Surf League",r"world surf league",("worldsurfleague.com",)),
        ("UN Web TV",r"un web tv|united nations",("un.org",)),
    ]
    for label,pattern,domains in extra:
        if re.search(pattern,n,re.I) and any(h==d or h.endswith("."+d) for d in domains):
            if label=="NHK WORLD" and "premium" in n: continue
            if label in ("DW","Euronews") and any(x in n for x in ("arabic","french","spanish","german","russian","persian")): continue
            return label
    if reviewed(r): return "Reviewed:"+h
    return ""

rows.sort(key=lambda r:(priority(r),r.get("country",""),r.get("name",""),r.get("stream_id","")))
ranked=[]
groups=defaultdict(list)
success=[]
ready=[]
stations=set()
stats=Counter()
for r in rows:
    sid=r["stream_id"]
    u=parsed(r)
    c=r.get("country","")
    n=r.get("name","")
    key=(c,r.get("channel_id") or r.get("tvg_id") or n)
    stations.add(key)
    history=past.get(sid,Counter())
    tech=history.get("success",0)>0
    g=group(r,u) if u else ""
    if blocked(r): state="restricted_or_avoid"
    elif not u: state="url_review_required"
    elif reviewed(r): state="reviewed"
    elif g: state="source_association_candidate"
    else: state="source_review_required"
    stats[state]+=1
    ranked.append((priority(r),sid,r.get("channel_id",""),c,r.get("language",""),n,r.get("category",""),u.hostname if u else "",g,state,sum(history.values()),history.get("success",0)))
    if tech:
        success.append(ranked[-1])
        if reviewed(r) and not blocked(r) and u:
            ready.append(r)
    if sid.isdecimal() and u and g and not blocked(r) and not history and c.upper()!="ID":
        groups[g].append(r)
save(run/"All candidates.csv",["priority","stream_id","channel_id","country","language","name","category","host","provider","review","attempts","successes"],ranked)
save(run/"Previous technical successes.csv",["priority","stream_id","channel_id","country","language","name","category","host","provider","review","attempts","successes"],success)
save(run/"Priority channels by country.csv",["country","priority","candidates"],[(c,k,v) for (c,k),v in Counter((r[3],r[0]) for r in ranked).most_common()])
# One candidate per channel in this batch, round-robin across provider families.
queues={}
for g,rs in groups.items():
    seen=set()
    unique=[]
    for r in rs:
        k=r.get("channel_id") or r.get("name")
        if k not in seen:
            seen.add(k);unique.append(r)
    queues[g]=deque(unique[:12])
order=sorted(queues,key=lambda g:min(priority(r) for r in queues[g]))
selected=[]
while any(queues.values()) and len(selected)<150:
    for g in order:
        if queues[g] and len(selected)<150: selected.append((g,queues[g].popleft()))
save(run/"Next checks.csv",["provider","stream_id","name","country"],[(g,r["stream_id"],r.get("name"),r.get("country")) for g,r in selected])
print("=== 作業14 全カタログ集計 ===",flush=True)
print("配信候補:",len(rows),"局・フィード行の概数:",len(stations))
print("優先度別:",dict(Counter(r[0] for r in ranked)))
print("分類:",dict(stats))
print("既存技術成功:",len(success),"追加技術試験:",len(selected))
print("対象配信元:",dict(Counter(g for g,r in selected)),flush=True)

# Trusted public entry pages, with no credentials or direct media extraction.
pages=[
("US News","CBS News 24/7","https://www.cbsnews.com/live/"),
("US News","ABC News Live","https://abcnews.com/US/abc-news-live/story?id=65127516"),
("US News","NBC News NOW","https://www.nbcnews.com/now"),
("US News","LiveNOW FOX","https://www.livenowfox.com/"),
("US News","Bloomberg","https://www.bloomberg.com/tv"),
("US News","Haystack Live","https://www.haystack.tv/live"),
("US News","NASA+","https://plus.nasa.gov/"),
("Japan","TVer","https://tver.jp/"),
("Japan","R Channel","https://channel.rakuten.co.jp/"),
("Japan","ABEMA","https://abema.tv/"),
("Japan","NHK ONE","https://www.nhk.jp/"),
("Japan","NHK WORLD","https://www3.nhk.or.jp/nhkworld/en/live/"),
("Philippines","GMA Kapuso Stream","https://www.gmanetwork.com/entertainment/kapusostream/"),
("Philippines","GMA News","https://www.gmanetwork.com/news/"),
("Philippines","ABS-CBN News","https://www.abs-cbn.com/live/news"),
("English / FAST","Plex","https://www.plex.tv/watch-free-tv/?lang=ja"),
("English / FAST","Pluto TV (region availability)","https://pluto.tv/"),
("English / International","ABC Australia News","https://iview.abc.net.au/collection/2435"),
("English / International","CityNews Toronto","https://toronto.citynews.ca/video/"),
("English / International","CityNews Edmonton","https://edmonton.citynews.ca/video/"),
("English / International","CityNews Calgary","https://calgary.citynews.ca/video/"),
("English / International","Sky News","https://news.sky.com/"),
("English / International","France24","https://www.france24.com/en/live"),
("English / International","Al Jazeera English","https://www.aljazeera.com/video/live/"),
("English / International","DW","https://www.dw.com/en/live-tv/s-100825"),
("English / International","CNA","https://www.channelnewsasia.com/"),
("Sports","Red Bull TV","https://www.redbull.com/jp-ja/discover"),
("Sports","World Surf League","https://www.worldsurfleague.com/"),
("Sports","DAZN Free (account conditions)","https://www.dazn.com/ja-JP/home"),
("Other","RTVE 24h","https://www.rtve.es/play/videos/directo/24h/"),
("Other","Peer TV","https://www.peer.tv/en/live-tv"),
("Other","TVRI","https://klik.tvri.go.id/"),
]
# Create independently of all media tests.
parts=["<!doctype html><html lang='ja'><meta charset='utf-8'><title>World TV</title>","<style>body{background:#15191f;color:#eee;font:24px sans-serif;margin:4vw}h1{font-size:42px}h2{color:#adc9ef}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:10px}a{display:block;background:#26364a;color:white;padding:15px;border-radius:8px;text-decoration:none}a:focus{outline:3px solid white}p{font-size:17px}</style>","<h1>WORLD TV</h1><p>公式サービスへの入口。日本での配信・ログイン・契約条件は各サービスに従います。地域制限は回避しません。重要なアカウントにはログインしません。</p>"]
for g in dict.fromkeys(g for g,n,u in pages):
    parts.append("<h2>"+html.escape(g)+"</h2><section>")
    for gg,n,u in pages:
        if gg==g: parts.append('<a href="'+html.escape(u,quote=True)+'">'+html.escape(n)+'</a>')
    parts.append("</section>")
parts.append("</html>")
launcher=desktop/"TV START.html"
launcher.write_text("\n".join(parts),encoding="utf-8")

# HEAD only. No redirects, no proxy, public IPv4 pinned; no response bodies.
import socket
import ipaddress
import shutil
def head(page):
    g,n,url=page
    try:
        if not shutil.which("curl"): return (g,n,"curl unavailable")
        h=urlsplit(url).hostname
        addresses={x[4][0] for x in socket.getaddrinfo(h,443,socket.AF_INET,socket.SOCK_STREAM)}
        if not addresses or not all(ipaddress.ip_address(a).is_global for a in addresses):
            return (g,n,"blocked DNS")
        ip=sorted(addresses)[0]
        p=subprocess.run(["curl","-q","-4","--noproxy","*","--proto","=https","--resolve",h+":443:"+ip,"--head","--silent","--output","/dev/null","--write-out","%{http_code}","--connect-timeout","8","--max-time","15",url],capture_output=True,text=True,timeout=18)
        return (g,n,"HTTP "+p.stdout.strip() if p.returncode==0 else "curl exit "+str(p.returncode))
    except Exception as e:
        return (g,n,type(e).__name__)
with ThreadPoolExecutor(max_workers=4) as pool:
    page_results=list(pool.map(head,pages))
save(run/"Official page checks.csv",["group","service","http_result"],page_results)
print("公式ページ接続確認:",len(page_results),"件（動画再生とは別）",flush=True)

# Existing media verification engine, one process. Keep historical results intact.
result_code=0
checks=[]
if selected:
    ids=run/"ids.txt"
    ids.write_text("".join(r["stream_id"]+"\n" for g,r in selected),encoding="ascii")
    p=subprocess.run([sys.executable,str(ops/"hp_repeat.py"),"run",str(db),str(ids),str(run/"results"),"--once","--gap-seconds","10","--confirm-isolation"])
    result_code=p.returncode
    checkfile=run/"results/checks.csv"
    if checkfile.is_file(): checks=read(checkfile)
status={r.get("stream_id"):r.get("status","unknown") for r in checks}
save(run/"New test results.csv",["provider","stream_id","name","status"],[(g,r["stream_id"],r.get("name"),status.get(r["stream_id"],"not_tested")) for g,r in selected])
ready.extend(r for g,r in selected if status.get(r["stream_id"])=="success" and reviewed(r) and not blocked(r))
# Trial playlist only for reviewed sources. Kodi playback still needs visual/audio confirmation.
lines=["#EXTM3U"]
seen=set()
for r in sorted(ready,key=priority):
    key=(r.get("country"),r.get("channel_id") or r.get("name"))
    u=parsed(r)
    if key in seen or not u: continue
    seen.add(key)
    c=re.sub(r"[^A-Za-z0-9]","",r.get("country","")) or "Other"
    lines.extend(['#EXTINF:-1 group-title="'+c+'",'+clean(r.get("name")),u.geturl()])
if len(lines)>1:
    (run/"Reviewed trial.m3u").write_text("\n".join(lines)+"\n",encoding="utf-8")
print("=== 作業14 最終結果 ===",flush=True)
print("全候補:",len(rows),"過去技術成功:",len(success))
print("新規技術試験:",dict(Counter(status.values())),"未実施:",len(selected)-len(status))
print("検証終了コード:",result_code)
print("利用条件確認済み試聴候補:",len(seen))
print("公式視聴入口:",len(pages),"HTTP結果:",dict(Counter(x[2] for x in page_results)))
for g,r in selected:
    print(g,ascii(r.get("name","")),status.get(r["stream_id"],"not_tested"))
print("=== 作業14 完了 ===",flush=True)
PY
python3 -m py_compile /tmp/worldtv_batch14.py &&
systemd-inhibit --what=sleep:idle --mode=block --who=WorldTV python3 -u /tmp/worldtv_batch14.py
```

## 実行後

「作業14 全カタログ集計」が出れば、追加操作は不要です。終わったら「作業14 全カタログ集計」と「作業14 最終結果」をフォームへ送ってください。全候補CSV、配信URL、DBは送信不要です。デスクトップの World TV / TV START.html は公式ページを開く入口です。日本からの再生確認は別途必要です。正式Kodiリストは未確認の配信を勝手に追加しません。

公式Kodiリポジトリの NHK Live、Red Bull TV、Pluto TV、NewsON も候補です。Kodi 20向け配布状況・日本からの動作は未確認です。Kodiの「アドオン」「リポジトリからインストール」「Kodi Add-on repository」「ビデオアドオン」で検索します。利用可能な版がある場合のみ導入します。非公式ZIPや不明なリポジトリは追加しません。

参考:
- https://kodi.wiki/view/Add-on:NHK_Live
- https://help.abc.net.au/hc/en-us/articles/13845760226831-How-can-I-access-ABC-services-overseas
- https://toronto.citynews.ca/video/
- https://edmonton.citynews.ca/video/
- https://calgary.citynews.ca/video/
- https://www.peer.tv/en/live-tv

全カタログの分類は一括で行いますが、配信接続件数は照合可能な候補数に依存します。意図的に処理を長引かせることはしません。利用条件・地域・Kodi再生の未確認事項は結果に残ります。
