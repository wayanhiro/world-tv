# HP COMMAND BOARD

更新：2026-12-03 / 作業16 — 固定226枠の無人一括検証

作業15で確定した226枠だけを対象にします。作業15は終了しているため、停止操作は不要です。Kodiは閉じたままにします。既存の隔離環境を維持してください。

今回の処理は、希望局の代替候補整理、過去の検証結果の再利用、公式配信元との照合候補の技術試験、集計、公式視聴入口の生成までを一度に行います。既知の地域制限・DRM・契約制限・安全遮断は回避しません。第三者の不明な中継配信を無差別に接続しません。利用条件の未確認は別に保持します。

最大3並列の技術試験は独立DBを使用し、同じ配信元系統を別ワーカーに分けません。既存の検証エンジンと通信制限を維持します。初回の実機並列試験です。利用可能な候補が少なければ早く終了します。無駄な待機や24時間の反復試験は行いません。

## これだけ実行

```bash
cd ~/.local/share/worldtv/WorldTV-1.2.0 &&
python3 -m worldtv preflight &&
cat > /tmp/worldtv_fixed16.py <<'PY'
import csv, re, html, sys, tempfile, subprocess, sqlite3
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit

app=Path.cwd()
ops=app.parent/"ops"
db=app/"tv.sqlite3"
out=Path.home()/"Desktop"/"World TV"
def read(p):
    with p.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
def save(p,head,rows):
    with p.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f)
        w.writerow(head)
        for row in rows:
            w.writerow([("'"+s if s.startswith(("=","+","-","@")) else s) for s in map(str,row)])
short=read(out/"15 Priority shortlist.csv")
alts=read(out/"15 Exact HP alternatives.csv")
if len(short)!=226 or len({r["rank"] for r in short})!=226:
    sys.exit("固定226枠と一致しないため停止します。")
ranks={r["rank"]:r for r in short}
if any(a["rank"] not in ranks for a in alts):
    sys.exit("代替表が固定リストと一致しません。")
ps=subprocess.run(["ps","-eo","args"],capture_output=True,text=True,check=True).stdout
if any("hp_repeat.py run " in x and "python3 " in x for x in ps.splitlines()):
    sys.exit("既存検証が実行中です。重複起動しません。")
run=Path(tempfile.mkdtemp(prefix="fixed16-",dir=out))
(ops/"fixed16-latest.txt").write_text(str(run)+"\n",encoding="utf-8")
def cmd(d,*args):
    return [sys.executable,"-m","worldtv","--db",str(d),*map(str,args)]
with tempfile.TemporaryDirectory() as t:
    p=Path(t)/"fresh.csv"
    subprocess.run(cmd(db,"export-csv",p),check=True)
    ids={a["stream_id"] for a in alts}
    local={r["stream_id"]:r for r in read(p) if r["stream_id"] in ids}
# Past SQLite outcomes, including prior successful attempts.
history=defaultdict(Counter)
with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True) as conn:
    for sid,status,count in conn.execute("SELECT stream_id,status,COUNT(*) FROM checks GROUP BY stream_id,status"):
        if str(sid) in ids: history[str(sid)][status]+=count
rules=[
("NHK",r"nhk world.japan",("nhkworld.jp","nhk.or.jp","nhkworld.webcdn.stream.ne.jp","nhkworld-tv.akamaized.net","nhkwlive-ojp.akamaized.net","nhkwlive-xjp.akamaized.net")),
("CBS",r"cbs news|cbsn",("cbsnews.com",)),
("ABC US",r"abc news live",("abcnews.com","abcnewsstream-f.akamaihd.net")),
("NBC",r"nbc news now",("nbcnews.com",)),
("FOX",r"fox.*(news|local)|livenow",("fox.com","livenowfox.com","foxla.com","fox5ny.com","fox5atlanta.com","fox26houston.com","fox10phoenix.com","fox13seattle.com","fox32chicago.com","fox2detroit.com","fox4news.com")),
("PBS",r"pbs news|newshour",("pbs.org",)),
("GMA",r"gma.*news",("gmanetwork.com",)),
("ABS-CBN",r"abs.cbn.*news|\banc\b",("abs-cbn.com",)),
("PTV",r"\bptv\b|people.s television",("ptvnews.ph",)),
("Sky",r"sky news",("sky.com","skynewsau-live.akamaized.net")),
("CityNews",r"citynews",("citynews.ca","citynewsregional.akamaized.net")),
("France24",r"france ?24",("france24.com",)),
("DW",r"\bdw\b|deutsche welle",("dw.com","dwamdstream103.akamaized.net")),
("RTVE",r"24 horas",("rtve.es",)),
("Al Jazeera",r"al jazeera.*english",("aljazeera.com",)),
("CNA",r"\bcna\b|channel newsasia",("channelnewsasia.com","mediacorp.sg")),
("Peer TV",r"peer tv",("iptv.peer.biz",)),
("Red Bull",r"red bull",("redbull.com","redbull.tv")),
("WSL",r"world surf league",("worldsurfleague.com",)),
("Weathernews",r"weathernews|ウェザーニュース",("weathernews.jp",)),
]
def parse(r):
    try:
        u=urlsplit(r.get("url") or r.get("stream_url") or "")
        if u.scheme not in ("http","https") or not u.hostname or u.port not in (None,80,443) or u.username is not None or u.password is not None or u.query or u.fragment: return None
        return u
    except ValueError: return None
def reviewed(r):
    return (r.get("rights_status"),r.get("contract_status"),r.get("safety_status"))==("confirmed","public","reviewed")
def blocked(r):
    n=r.get("name","").casefold()
    return any(x in n for x in ("geo-blocked","geoblocked","geo blocked","subscription","pay-per-view","drm")) or r.get("rights_status") not in ("confirmed","unreviewed") or r.get("contract_status") not in ("public","unreviewed") or r.get("safety_status") not in ("reviewed","unreviewed")
def association(r,u):
    n=r.get("name","").casefold()
    if "premium" in n: return ""
    for label,pattern,domains in rules:
        if re.search(pattern,n,re.I) and any(u.hostname==d or u.hostname.endswith("."+d) for d in domains):
            return label
    return ""
def family(u,label):
    # Shared CDNs remain in one worker; other sources use the owner group.
    h=u.hostname
    for d in ("akamaized.net","akamaihd.net","cloudfront.net","amagi.tv","stream.ne.jp"):
        if h==d or h.endswith("."+d): return d
    return label or h
records=defaultdict(list)
selected=defaultdict(list)
used=set()
for a in alts:
    rank=a["rank"];sid=a["stream_id"]
    r=local.get(sid)
    if not r: continue
    u=parse(r)
    h=history[sid]
    label=association(r,u) if u else ""
    state="review_required"
    if blocked(r) or a.get("review_state")=="restricted_or_avoid" or any(h[x] for x in ("blocked_target","skipped_policy","geo_blocked","drm")): state="restricted_or_avoid"
    elif not u: state="url_review_required"
    elif reviewed(r): state="reviewed"
    elif label: state="source_association_candidate"
    records[rank].append((sid,state,label,u,r,h))
for rank in sorted(ranks,key=int):
    candidates=records[rank]
    # Keep successful prior results; check one new representative only if needed.
    if any(h["success"] and state not in ("restricted_or_avoid","url_review_required") for sid,state,label,u,r,h in candidates): continue
    for sid,state,label,u,r,h in sorted(candidates,key=lambda x:(x[1]!="reviewed",sum(x[5].values()),int(x[0]))):
        if state not in ("reviewed","source_association_candidate") or sid in used or not u or not sid.isdecimal(): continue
        if sum(h.values()) and not reviewed(r): continue
        selected[family(u,label)].append((rank,sid))
        used.add(sid)
        break
save(run/"candidate-audit.csv",["rank","stream_id","name","state","source_association","past_attempts","past_success"],[(rank,sid,r.get("name",""),state,label,sum(h.values()),h["success"]) for rank,items in records.items() for sid,state,label,u,r,h in items])
# Official viewing route index, limited to requested names/categories.
pages=[
(r"^ABC$|^ABC News Live$","US","https://abcnews.com/"),
(r"^CBS$|^CBS News","US","https://www.cbsnews.com/live/"),
(r"^NBC$|^NBC News","US","https://www.nbcnews.com/now"),
(r"^FOX$|^Fox News|^LiveNOW","US","https://www.fox.com/"),
(r"^PBS$","US","https://www.pbs.org/"),
(r"^The CW$","US","https://www.cwtv.com/"),
(r"^CNN","*","https://www.cnn.com/"),
(r"^Bloomberg","*","https://www.bloomberg.com/tv"),
(r"^NHK WORLD","*","https://www3.nhk.or.jp/nhkworld/en/live/"),
(r"^NHK","JP","https://www.nhk.jp/"),
(r"^BBC","*","https://www.bbc.com/"),
(r"^Sky News","*","https://news.sky.com/"),
(r"^ABC News","AU","https://iview.abc.net.au/collection/2435"),
(r"^ABC TV","AU","https://www.abc.net.au/"),
(r"^CBC","CA","https://www.cbc.ca/"),
(r"^CityNews","CA","https://toronto.citynews.ca/video/"),
(r"^CTV","CA","https://www.ctv.ca/"),
(r"^GMA|^GTV","PH","https://www.gmanetwork.com/"),
(r"^ABS.CBN|^ANC","PH","https://www.abs-cbn.com/news"),
(r"^France ?24","*","https://www.france24.com/en/live"),
(r"^Al Jazeera","*","https://www.aljazeera.com/video/live/"),
(r"^MTV|Catfish|Jersey Shore|Teen Mom|Ridiculousness|The Hills","*","https://www.mtv.com/"),
(r"^Disney","*","https://www.disneyplus.com/"),
(r"^ESPN","*","https://www.espn.com/"),
(r"^Discovery","*","https://www.discovery.com/"),
(r"^National Geographic","*","https://www.nationalgeographic.com/"),
(r"^DAZN","*","https://www.dazn.com/"),
(r"^Red Bull","*","https://www.redbull.com/jp-ja/discover"),
]
def routes(row):
    n=row["name"];c=row["representative_country"];cat=row["category"]
    urls=[u for p,cc,u in pages if (cc=="*" or cc==c) and re.search(p,n,re.I)]
    if cat=="FAST": urls.extend(["https://www.plex.tv/watch-free-tv/?lang=ja","https://pluto.tv/"])
    if c=="JP" and not n.casefold().startswith("nhk world"): urls.extend(["https://tver.jp/","https://channel.rakuten.co.jp/"])
    return list(dict.fromkeys(urls))
def dashboard():
    parts=["<!doctype html><html lang='ja'><meta charset='utf-8'><title>World TV</title><style>body{font:20px sans-serif;background:#171b22;color:#eee;margin:3vw}a{color:#b8dbff}td,th{padding:8px;text-align:left}table{border-collapse:collapse}tr:nth-child(even){background:#26313f}</style>","<h1>World TV / 希望226枠</h1><p>公式サービスへの入口。利用可否、契約、地域条件は別途確認。動画再生を保証しません。</p><table><tr><th>順位</th><th>希望局</th><th>公式サービス入口</th></tr>"]
    for r in short:
        urls=routes(r)
        links=" / ".join('<a href="'+html.escape(u,quote=True)+'">'+html.escape(urlsplit(u).hostname or "")+'</a>' for u in urls)
        parts.append("<tr><td>"+html.escape(r["rank"])+"</td><td>"+html.escape(r["name"])+"</td><td>"+(links or "調査対象")+"</td></tr>")
    parts.append("</table></html>")
    (out/"16 Wanted TV.html").write_text("\n".join(parts),encoding="utf-8")
dashboard()
# Whole provider families are assigned to separate copies, never shared DB writers.
buckets=[[],[],[]]
for group,items in sorted(selected.items(),key=lambda p:-len(p[1])):
    min(buckets,key=len).extend(items)
jobs=[]
for i,items in enumerate(buckets,1):
    if not items: continue
    d=run/("worker"+str(i));d.mkdir()
    copy=d/"tv.sqlite3"
    subprocess.run(cmd(db,"backup-db",copy),check=True)
    (d/"ids.txt").write_text("".join(s+"\n" for rank,s in items),encoding="ascii")
    jobs.append((i,d,copy,items))
print("=== 作業16 無人処理開始 ===",flush=True)
print("固定希望枠:",len(short),"代替配信行:",len(alts),flush=True)
print("技術試験:",sum(map(len,selected.values())),"件 / ワーカー:",len(jobs),flush=True)
print("既存技術成功のある希望枠:",sum(any(x[5]["success"] for x in items) for items in records.values()),flush=True)
print("公式入口付き希望枠:",sum(bool(routes(r)) for r in short),flush=True)
def worker(job):
    i,d,copy,items=job
    print("Worker",i,"開始:",len(items),flush=True)
    with (d/"worker.log").open("w",encoding="utf-8") as f:
        p=subprocess.run([sys.executable,str(ops/"hp_repeat.py"),"run",str(copy),str(d/"ids.txt"),str(d/"results"),"--once","--gap-seconds","10","--confirm-isolation"],stdout=f,stderr=subprocess.STDOUT)
    print("Worker",i,"終了:",p.returncode,flush=True)
    return i,d,items,p.returncode
finished=[]
if jobs:
    with ThreadPoolExecutor(max_workers=3) as pool:
        finished=list(pool.map(worker,jobs))
new={}
for i,d,items,rc in finished:
    p=d/"results/checks.csv"
    if p.is_file():
        for x in read(p): new[x["stream_id"]]=x["status"]
summary=[]
m3u=["#EXTM3U"]
for rank in sorted(ranks,key=int):
    row=ranks[rank]
    items=records[rank]
    tech=[x for x in items if (x[5]["success"] or new.get(x[0])=="success") and x[1] not in ("restricted_or_avoid","url_review_required")]
    approved=[x for x in tech if x[1]=="reviewed" and x[3]]
    if approved:
        sid,state,label,u,r,h=approved[0]
        name=" ".join(row["name"].split())
        m3u.extend(['#EXTINF:-1 group-title="World TV",'+name,u.geturl()])
    summary.append((rank,row["name"],row["category"],len(items),len(tech),len(approved),";".join(routes(row)),"technical_success" if tech else "no_technical_success"))
save(run/"226-results.csv",["rank","name","category","local_alternatives","technical_success_candidates","reviewed_success_candidates","official_service_routes","status"],summary)
save(run/"new-tests.csv",["stream_id","status"],new.items())
if len(m3u)>1:
    (run/"Reviewed trial.m3u").write_text("\n".join(m3u)+"\n",encoding="utf-8")
print("=== 作業16 最終結果 ===",flush=True)
print("固定希望枠:",len(short))
print("配信候補あり:",sum(x[3]>0 for x in summary))
print("技術成功あり:",sum(x[4]>0 for x in summary))
print("利用条件確認済み技術成功:",sum(x[5]>0 for x in summary))
print("新規試験:",dict(Counter(new.values())))
print("新規未実施:",len(used)-len(new))
print("公式入口付き希望枠:",sum(bool(x[6]) for x in summary))
print("ワーカー終了コード:",[(i,rc) for i,d,items,rc in finished])
print("独立DBの結果は保存済み。元DBへの統合は未実施。")
print("=== 作業16 完了 ===",flush=True)
PY
python3 -m py_compile /tmp/worldtv_fixed16.py &&
systemd-inhibit --what=sleep:idle --mode=block --who=WorldTV python3 -u /tmp/worldtv_fixed16.py
```

「作業16 無人処理開始」と表示されたらそのまま離れて構いません。処理中はターミナルを閉じません。モニターは消灯して構いません。途中のフォーム送信は不要です。終了後に「作業16 最終結果」をフォームへ送信します。

出力はデスクトップの World TV に保存されます。公式入口付き希望枠は公式視聴ページへの関連付けであり、実際に日本から視聴できる局数ではありません。既存の利用条件確認済み候補が0件なら正式M3Uは生成されません。初回技術試験の成功はKodi実再生の成功と別です。非公式配信や契約制限の確認を飛ばしてリストに追加しません。
