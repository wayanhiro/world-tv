# HP COMMAND BOARD

更新：2026-12-03 / 作業17 — 固定226枠・630候補の無人接続調査

作業16は新規試験0件で終了しました。今回は狭い配信元名の一致条件で全件を除外する処理をやめます。固定226枠とその630代替候補だけを対象にし、接続の可否を調べます。既知の契約制限、地域制限、DRM、安全遮断、認証情報付きURLは対象外です。利用条件未確認の配信はHTTP HEADのみとし、映像やプレイリストの本文を取得しません。接続成功は再生成功ではありません。

既存の隔離ネットワークを維持します。作業16は終了済みなので、停止操作は不要です。Kodiは停止しておきます。

## 下の1ブロックを実行

~~~bash
cd ~/.local/share/worldtv/WorldTV-1.2.0 &&
python3 -m worldtv preflight &&
cat > /tmp/worldtv_reach17.py <<'PY'
import csv, re, sys, subprocess, tempfile, sqlite3, time, os, shutil
import ipaddress, threading
from pathlib import Path
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urlsplit
from html.parser import HTMLParser

app = Path.cwd()
ops = app.parent / "ops"
db = app / "tv.sqlite3"
out = Path.home() / "Desktop" / "World TV"
def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))
def safe(s):
    s = " ".join(str(s or "").split())
    return "'" + s if s.startswith(("=", "+", "-", "@")) else s
def save(p, head, rows):
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(head)
        for row in rows:
            w.writerow([safe(v) if not isinstance(v, int) else v for v in row])

short = read(out / "15 Priority shortlist.csv")
alts = read(out / "15 Exact HP alternatives.csv")
if len(short) != 226 or len(alts) != 630:
    sys.exit("固定226枠・630候補と一致しません。")
ranks = {r["rank"]: r for r in short}
if len(ranks) != 226 or any(a["rank"] not in ranks for a in alts):
    sys.exit("固定リストが不整合です。")
if not shutil.which("curl") or not shutil.which("getent"):
    sys.exit("curl/getentがありません。通信は開始していません。")
run = Path(tempfile.mkdtemp(prefix="reach17-", dir=out))
(ops / "reach17-latest.txt").write_text(str(run)+"\n", encoding="utf-8")
ids = {a["stream_id"] for a in alts}
with tempfile.TemporaryDirectory() as t:
    p = Path(t) / "fresh.csv"
    subprocess.run([sys.executable, "-m", "worldtv", "--db", str(db), "export-csv", str(p)], check=True)
    local = {r["stream_id"]: r for r in read(p) if r["stream_id"] in ids}
history = defaultdict(Counter)
with sqlite3.connect(db.resolve().as_uri()+"?mode=ro", uri=True) as conn:
    for sid, state, count in conn.execute("SELECT stream_id,status,COUNT(*) FROM checks GROUP BY stream_id,status"):
        if str(sid) in ids:
            history[str(sid)][state] += count
def checked_url(s):
    try:
        if any(ord(c)<32 or ord(c)==127 for c in s): return None
        u = urlsplit(s)
        h = u.hostname
        if u.scheme not in ("http","https") or not h or u.port not in (None,80,443): return None
        if u.username is not None or u.password is not None or u.query or u.fragment: return None
        if not re.fullmatch(r"[a-zA-Z0-9.-]+",h): return None
        if u.port is not None and u.port != (443 if u.scheme=="https" else 80): return None
        try:
            ipaddress.ip_address(h)
            return None
        except ValueError:
            pass
        return u
    except (ValueError, TypeError):
        return None
def restricted(r, a):
    n = (r.get("name") or "").casefold()
    if a.get("review_state") == "restricted_or_avoid": return True
    if any(x in n for x in ("geo-blocked","geoblocked","geo blocked","subscription","pay-per-view","drm")): return True
    if r.get("rights_status") not in ("confirmed","unreviewed"): return True
    if r.get("contract_status") not in ("public","unreviewed"): return True
    if r.get("safety_status") not in ("reviewed","unreviewed"): return True
    if any(history[r["stream_id"]][k] for k in ("blocked_target","geo_blocked","geoblocked","drm","skipped_policy")): return True
    return False
def family(h):
    parts = h.lower().split(".")
    return ".".join(parts[-2:])

# All rows remain in the report, including exclusions.
rows = []
tasks = {}
for a in alts:
    sid = a["stream_id"]
    r = local.get(sid)
    state = "queued"
    url = ""
    h = ""
    if not r:
        state = "missing_db"
    elif restricted(r,a):
        state = "known_restriction"
    elif history[sid]["success"]:
        state = "previous_technical_success"
    else:
        url = r.get("url") or r.get("stream_url") or ""
        u = checked_url(url)
        if not u:
            state = "url_review_required"
        else:
            h = u.hostname
            tasks.setdefault(url, ("candidate", h))
    rows.append((a["rank"], sid, a["name"], a["country"], h, state, url if state=="queued" else ""))
# Check the previously generated official service index too.
class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = set()
    def handle_starttag(self, tag, attrs):
        if tag=="a":
            u=dict(attrs).get("href","")
            if u.startswith("https://"):
                self.urls.add(u)
links=Links()
page=out/"16 Wanted TV.html"
if page.is_file():
    links.feed(page.read_text(encoding="utf-8"))
for url in sorted(links.urls):
    u=checked_url(url)
    if u:
        tasks.setdefault(url,("official_page",u.hostname))
groups=defaultdict(list)
for url,(kind,h) in tasks.items():
    groups[family(h)].append((url,kind,h))

# Public IPv4 only, direct DNS-pinned requests, no redirect following,
# no proxies or cookies, no response body, no credentials.
def head(url,h):
    u=urlsplit(url)
    port=443 if u.scheme=="https" else 80
    try:
        p=subprocess.run(["getent","ahostsv4",h],capture_output=True,text=True,timeout=8)
        addresses={line.split()[0] for line in p.stdout.splitlines() if line.split()}
        if p.returncode or not addresses: return ("dns_failed","","")
        if not all(ipaddress.IPv4Address(a).is_global for a in addresses):
            return ("blocked_dns","","")
        ip=sorted(addresses)[0]
        p=subprocess.run(["curl","-q","-4","--noproxy","*","--proto","=http,https",
            "--resolve",h+":"+str(port)+":"+ip,"--head","--silent","--output","/dev/null",
            "--write-out","%{http_code}\t%{content_type}","--connect-timeout","8",
            "--max-time","15","--url",url],capture_output=True,text=True,timeout=20)
        if p.returncode:
            return ("curl_"+str(p.returncode),"","")
        code,_,typ=p.stdout.partition("\t")
        typ=typ.strip().split(";")[0][:100]
        return ("http",code.strip(),typ)
    except subprocess.TimeoutExpired:
        return ("timeout","","")
    except (OSError,ValueError):
        return ("local_or_dns_error","","")

lock=threading.Lock()
results={}
progress=0
journal=run/"connection-progress.csv"
with journal.open("w",encoding="utf-8",newline="") as jf:
    writer=csv.writer(jf)
    writer.writerow(["kind","host","candidate_ids","result","http","content_type"])
    jf.flush()
    by_url=defaultdict(set)
    for rank,sid,name,country,h,state,url in rows:
        if state=="queued": by_url[url].add(sid)
    def worker(items):
        global progress
        last=None
        for url,kind,h in items:
            if last is not None:
                time.sleep(max(0,10-(time.monotonic()-last)))
            last=time.monotonic()
            result=head(url,h)
            with lock:
                results[url]=result
                writer.writerow([kind,h,"|".join(sorted(by_url[url])),*map(safe,result)])
                jf.flush()
                os.fsync(jf.fileno())
                progress+=1
                if progress==1 or progress%10==0 or progress==len(tasks):
                    print("進捗:",progress,"/",len(tasks),flush=True)
    print("=== 作業17 無人接続調査開始 ===",flush=True)
    print("固定希望枠:",len(short),"代替候補:",len(alts),flush=True)
    print("候補内訳:",dict(Counter(r[5] for r in rows)),flush=True)
    print("重複除外後のHTTP接続予定:",len(tasks),"配信元系統:",len(groups),"最大並列:4",flush=True)
    if tasks:
        with ThreadPoolExecutor(max_workers=4) as pool:
            futures=[pool.submit(worker,items) for _,items in sorted(groups.items(),key=lambda x:-len(x[1]))]
            for f in as_completed(futures):
                f.result()
    else:
        print("接続可能な調査対象がありません。",flush=True)
report=[]
per_rank=defaultdict(list)
for rank,sid,name,country,h,state,url in rows:
    result,code,typ=results.get(url,("not_requested","",""))
    report.append((rank,sid,name,country,h,state,result,code,typ,history[sid]["success"]))
    per_rank[rank].append((state,result,code,typ))
save(run/"630-candidate-results.csv",["rank","stream_id","name","country","host","review","result","http","content_type","previous_technical_successes"],report)
summary=[]
for rank,r in ranks.items():
    rr=per_rank[rank]
    success=any(x[0]=="previous_technical_success" for x in rr)
    reach=any(x[1]=="http" and x[2].startswith("2") for x in rr)
    redirect=any(x[1]=="http" and x[2].startswith("3") for x in rr)
    access_denied=any(x[1]=="http" and x[2] in ("401","403","451") for x in rr)
    summary.append((rank,r["name"],len(rr),int(success),int(reach),int(redirect),int(access_denied)))
save(run/"226-channel-summary.csv",["rank","name","alternatives","previous_decode_success","HTTP_2xx","HTTP_3xx","access_denied"],summary)
save(run/"official-page-results.csv",["host","result","http","content_type"],[(h,*results.get(url,("not_requested","",""))) for url,(kind,h) in tasks.items() if kind=="official_page"])
print("=== 作業17 最終結果 ===",flush=True)
print("固定希望枠:",len(short),"代替候補:",len(alts))
print("候補内訳:",dict(Counter(r[5] for r in rows)))
print("実施した接続調査:",len(results))
print("接続結果:",dict(Counter(code if state=="http" else state for state,code,typ in results.values())))
print("HTTP 2xxの配信候補がある希望枠:",sum(r[4] for r in summary))
print("過去のデコード成功あり:",sum(r[3] for r in summary))
print("公式ページ確認:",sum(kind=="official_page" for kind,h in tasks.values()))
print("新規映像デコードは実施していません。接続結果は視聴可否と別です。")
print("=== 作業17 完了 ===",flush=True)
PY
python3 -m py_compile /tmp/worldtv_reach17.py &&
systemd-inhibit --what=sleep:idle --mode=block --who=WorldTV python3 -u /tmp/worldtv_reach17.py
~~~

「作業17 無人接続調査開始」の直後にHTTP接続予定数が表示されます。その数が0でなければ、調査を自動継続します。最大4並列、同じドメイン系統は10秒以上間隔をあけます。結果は1件ずつ保存し、途中操作は不要です。モニター消灯可。PC本体とターミナルはそのまま。

処理は対象数に応じて終了します。意図的に一晩待機させることはしません。実際の検証時間・対象数はHPのデータ次第です。

終わったら「作業17 最終結果」を非公開フォームに送ってください。CSVと実配信URLはHPに残してください。元DB・Kodi設定は変更しません。HTTP 2xxでも動画の再生や利用許諾を証明したことにはならず、未確認配信をKodiに自動登録しません。
