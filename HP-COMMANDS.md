# HP コマンドボード

更新：2026-12-03 / 作業 13 改訂版 — 明日のテレビ接続を最優先

## 準備

旧24時間試験のターミナルで、周回間の待機中に Ctrl + C を押して終了します。プロンプトが戻ることを確認してください。稼働記録専用のターミナルも Ctrl + C で終了できます。保存済みのデータは削除しません。

新しいターミナルで下の1ブロックをコピーして実行します。既存の専用有線LAN・隔離設定を維持し、Wi-Fi、Bluetooth、VPNは無効、Kodiは停止した状態とします。

この作業では視聴希望の順位を再構成し、公式視聴サービスへの入口を作り、既存候補の中から公式配信元との照合候補を優先して初回技術試験します。試験結果を権利確認済みとして自動承認することはありません。地域制限・認証・DRMは回避しません。

```bash
cd ~/.local/share/worldtv/WorldTV-1.2.0 &&
cat > /tmp/worldtv_tv_ready.py <<'PY'
import csv
import html
import re
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict, deque
from pathlib import Path
from urllib.parse import urlsplit
import fcntl

app = Path.cwd()
ops = app.parent / "ops"
db = app / "tv.sqlite3"
out = Path.home() / "Desktop" / "World TV"
out.mkdir(parents=True, exist_ok=True)
def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))
def save_csv(p, head, rows):
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)
def clean(s):
    return " ".join(str(s or "").split())
def safe_cell(s):
    s = clean(s)
    return "'" + s if s.startswith(("=", "+", "-", "@")) else s

# Browser fallback: only official service pages, not copied media URLs.
pages = [
    ("US / English", "CBS News 24/7", "https://www.cbsnews.com/live/"),
    ("US / English", "ABC News Live", "https://abcnews.com/US/abc-news-live/story?id=65127516"),
    ("US / English", "NBC News NOW", "https://www.nbcnews.com/now"),
    ("US / English", "LiveNOW from FOX", "https://www.livenowfox.com/"),
    ("US / English", "Bloomberg TV", "https://www.bloomberg.com/tv"),
    ("US / English", "NASA+", "https://plus.nasa.gov/"),
    ("Japan / Japanese", "TVer", "https://tver.jp/"),
    ("Japan / Japanese", "Rチャンネル 無料テレビ", "https://channel.rakuten.co.jp/"),
    ("Japan / Japanese", "NHK ONE (利用条件・登録を確認)", "https://www.nhk.jp/"),
    ("Japan / Japanese", "ABEMA", "https://abema.tv/"),
    ("Japan / English", "NHK WORLD-JAPAN", "https://www3.nhk.or.jp/nhkworld/en/live/"),
    ("Philippines", "GMA Kapuso Stream", "https://www.gmanetwork.com/entertainment/kapusostream/"),
    ("Philippines", "GMA News", "https://www.gmanetwork.com/news/"),
    ("Philippines", "ABS-CBN News Live", "https://www.abs-cbn.com/live/news"),
    ("UK / English", "Sky News", "https://news.sky.com/"),
    ("Australia / English", "ABC News", "https://www.abc.net.au/news/"),
    ("International / English", "France 24", "https://www.france24.com/en/live"),
    ("International / English", "Al Jazeera English", "https://www.aljazeera.com/video/live/"),
    ("FAST / Entertainment", "Plex Live TV", "https://www.plex.tv/watch-free-tv/?lang=ja"),
    ("FAST / Entertainment", "Pluto TV (提供地域のみ)", "https://pluto.tv/"),
    ("Indonesia", "TVRI Klik", "https://klik.tvri.go.id/"),
]
parts = ['<!doctype html><html lang="ja"><meta charset="utf-8"><title>World TV</title>',
    '<style>body{background:#14171b;color:white;font:24px sans-serif;margin:5vw}h1{font-size:48px}h2{font-size:25px;color:#bfc8d5}a{display:inline-block;padding:16px;margin:6px;background:#303a48;color:white;text-decoration:none;border-radius:8px}a:focus{outline:4px solid #fff}p{font-size:18px;color:#ddd}</style>',
    '<h1>WORLD TV</h1><p>公式視聴サービス。提供地域・契約条件に従って利用してください。日本からの再生は未確認です。</p>']
last = None
for group, name, url in pages:
    if group != last:
        parts.append("<h2>"+html.escape(group)+"</h2>")
        last = group
    parts.append('<a href="'+html.escape(url, quote=True)+'">'+html.escape(name)+'</a>')
parts.append("</html>")
(out / "START HERE.html").write_text("\n".join(parts), encoding="utf-8")

# Read local inventory only. Retain all matched candidates in a ranked list.
local = {r["stream_id"]:r for r in read(ops / "local2.csv")}
a = {}
for r in read(ops / "watch-a.csv"):
    for feed in (r.get("公開フィードID") or "").split("|"):
        a[((r.get("公開局ID") or "").casefold(), feed.strip().casefold())] = r
def priority(country, name, meta):
    lang = (meta.get("言語") or meta.get("language") or "").casefold()
    brand = (meta.get("ブランド") or "").casefold()
    category = (meta.get("公開カテゴリ") or "").casefold()
    country = country.upper()
    if country == "US":
        score = 0
    elif country == "JP":
        score = 5
    elif country == "PH":
        score = 20
    elif country in ("GB","AU","CA","NZ","IE"):
        score = 30
    elif "eng" in lang or "jpn" in lang or "tgl" in lang or "fil" in lang:
        score = 35
    elif country == "ID":
        score = 65
    else:
        score = 90
    if brand and score < 65:
        score -= 4
    if any(w in (name+" "+brand).casefold() for w in ("espn","mtv","disney","discovery","national geographic","hbo","cnn","fox","cbs","abc","nbc","pbs","bloomberg","sky","nickelodeon","cartoon network","pluto")) and score < 65:
        score -= 3
    if country == "ID" and name.casefold().startswith("tvri "):
        score += 20
    return score, lang, brand, category

# Narrow owner/CDN associations; association is not proof of usage permission.
def source_group(c, n, h):
    if n.startswith("cbs news") and (h.endswith(".cbsnews.com") or h == "cbsnews.com"):
        return "CBS News"
    if c == "US" and n.startswith("abc news live") and (h.endswith(".abcnews.com") or h == "abcnews.com" or h == "abcnewsstream-f.akamaihd.net"):
        return "ABC News US"
    if c == "US" and n.startswith("nbc news now") and (h.endswith(".nbcnews.com") or h == "nbcnews.com"):
        return "NBC News NOW"
    if n.startswith("bloomberg") and (h == "bloomberg.com" or h.endswith(".bloomberg.com")):
        return "Bloomberg"
    if n.startswith("nhk world-japan") and h in ("nhkworld.webcdn.stream.ne.jp","nhkworld-tv.akamaized.net"):
        return "NHK World-Japan"
    if c == "PH" and n.startswith("cltv 36") and h == "live.cltv36.tv":
        return "CLTV 36"
    if c == "PH" and n.startswith(("gma news","gma integrated news")) and h.endswith(".gmanetwork.com"):
        return "GMA"
    if c == "PH" and n.startswith(("abs-cbn news","anc")) and h.endswith(".abs-cbn.com"):
        return "ABS-CBN"
    if c == "AU" and n.startswith("abc news") and h == "abc-news-dmd-streams-1.akamaized.net":
        return "ABC News AU"
    if c == "GB" and n.startswith("sky news") and h.endswith(".sky.com"):
        return "Sky News UK"
    if n.startswith("france 24") and "arabic" not in n and "french" not in n and "spanish" not in n and h == "live.france24.com":
        return "France 24"
    if n.startswith("al jazeera english") and h.endswith(".aljazeera.com"):
        return "Al Jazeera English"
    if c == "ID" and n.startswith("tvri ") and h == "ott-balancer.tvri.go.id" and not any(w in n for w in ("sport","national","nasional")):
        return "TVRI regional"
    return ""

seen = set()
ranked = []
groups = defaultdict(list)
for m in read(ops / "match/HP照合.csv"):
    sid = m["HP配信ID"]
    if sid in seen or sid not in local or m["照合結果"] != "局ID・フィード一致":
        continue
    seen.add(sid)
    r = local[sid]
    name = clean(m["HP局名"])
    n = name.casefold()
    c = m["国"]
    meta = a.get((m["公開局ID"].casefold(),(m.get("公開フィードID") or "").casefold()),{})
    score, lang, brand, cat = priority(c,name,meta)
    try:
        u = urlsplit(r.get("url") or r.get("stream_url") or "")
        h = u.hostname or ""
        valid = u.scheme in ("http","https") and u.port in (None,80,443) and not u.username and not u.password and not u.query and not u.fragment
    except ValueError:
        h, valid = "", False
    g = source_group(c,n,h)
    restricted = any(x in n for x in ("geo-blocked","geoblocked","geo blocked","subscription","pay-per-view","drm"))
    blocked = r.get("rights_status") not in ("unreviewed","confirmed") or r.get("contract_status") not in ("unreviewed","public") or r.get("safety_status") not in ("unreviewed","reviewed")
    state = "restricted_or_avoid" if restricted or blocked else "source_review_candidate" if g and valid else "source_review_required"
    ranked.append((score,sid,c,name,lang,brand,cat,h,g,state))
    if state == "source_review_candidate" and sid.isdecimal():
        groups[g].append((score,sid,c,name,h))
ranked.sort(key=lambda r:(r[0],r[3].casefold(),r[1]))
save_csv(out / "Wanted channels.csv",["priority_score","stream_id","country","station","language","brand","category","host","source_group","review_state"],([safe_cell(v) for v in row] for row in ranked))

# Spread the initial checks across owners; do not spend the night on one region.
ordered = sorted(groups, key=lambda g:min(r[0] for r in groups[g]))
queues = {}
for g in ordered:
    items = sorted(groups[g],key=lambda r:(r[0],r[3].casefold()))
    queues[g] = deque(items[:0 if g == "TVRI regional" else 12])
chosen = []
while any(queues.values()) and len(chosen)<100:
    for g in ordered:
        if queues[g] and len(chosen)<100:
            chosen.append((g,*queues[g].popleft()))
save_csv(out / "Source candidates.csv",["group","priority_score","stream_id","country","station","host"],([safe_cell(v) for v in row] for row in chosen))
print("=== 作業13 準備結果 ===",flush=True)
print("視聴希望一覧:",len(ranked),"件")
print("公式サービス入口:",len(pages),"件")
print("初回技術試験候補:",len(chosen),"件")
for g in ordered:
    print(g, sum(1 for row in chosen if row[0]==g))
print("デスクトップの World TV / START HERE.html を開くと公式視聴サービス一覧が使えます。",flush=True)
if not chosen:
    sys.exit("公式配信元の照合候補がないため試験は開始しません。")

# No duplicate writers. The installed helper uses this same advisory lock.
with (app / ".worldtv-24h.lock").open("a") as lock:
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit("以前の検証が実行中です。停止してから同じブロックを実行してください。")
    fcntl.flock(lock,fcntl.LOCK_UN)
subprocess.run([sys.executable,"-m","worldtv","preflight"],check=True)
run = Path(tempfile.mkdtemp(prefix="tv-ready-",dir=ops))
(ops / "tv-ready-latest.txt").write_text(run.name+"\n",encoding="utf-8")
idfile = run / "ids.txt"
idfile.write_text("".join(r[2]+"\n" for r in chosen),encoding="ascii")
print("=== 作業13 初回技術試験開始 ===",flush=True)
result = subprocess.run(["systemd-inhibit","--what=sleep:idle","--mode=block","--who=WorldTV",sys.executable,str(ops/"hp_repeat.py"),"run",str(db),str(idfile),str(run/"results"),"--once","--gap-seconds","10","--confirm-isolation"])
p = run / "results/checks.csv"
checks = read(p) if p.is_file() else []
status = {r["stream_id"]:r["status"] for r in checks}
save_csv(out / "Initial test results.csv",["group","station","stream_id","technical_status","usage_status"],([safe_cell(g),safe_cell(name),sid,status.get(sid,"not_tested"),"review_required"] for g,score,sid,c,name,h in chosen))
print("=== 作業13 結果 ===")
print("終了コード:",result.returncode)
print("検証結果:",dict(Counter(r["status"] for r in checks)))
for g,score,sid,c,name,h in chosen:
    print(g,ascii(name),status.get(sid,"not_tested"))
approved = []
for g,score,sid,c,name,h in chosen:
    r = local[sid]
    if status.get(sid) == "success" and (r.get("rights_status"),r.get("contract_status"),r.get("safety_status")) == ("confirmed","public","reviewed"):
        url = r.get("url") or r.get("stream_url") or ""
        if url and not any(ch in url for ch in ("\r","\n")):
            approved.append((c,name,url))
if approved:
    lines = ["#EXTM3U"]
    for c,name,url in approved:
        lines.extend(['#EXTINF:-1 group-title="'+re.sub(r"[^A-Za-z0-9]","",c)+'",'+clean(name),url])
    (out / "Starter.m3u").write_text("\n".join(lines)+"\n",encoding="utf-8")
print("利用条件確認済み・技術成功のM3U候補:",len(approved))
print("権利・利用条件未確認の成功候補は結果CSVに保持します。")
print("=== 作業13 完了 ===",flush=True)
sys.exit(result.returncode)
PY
python3 -m py_compile /tmp/worldtv_tv_ready.py &&
python3 -u /tmp/worldtv_tv_ready.py
```

デスクトップの World TV フォルダーに視聴希望の優先順位表、公式サービスの入口、初回技術試験の結果を保存します。公式視聴ページのリンク集は試験の完了前から利用できます。

開始できたら操作不要です。終わったら「作業13 準備結果」と「作業13 結果」の部分を結果フォームへ送ってください。既存の試験の中断で未完了の検証キューが残った場合、既存ヘルパーは自動停止するので結果を送ってください。配信URL全文、認証情報、実DBは送信不要です。

既存プログラムは同時検証1件で設計されており、同じDBへの並行起動はしません。今回は実機試験済みのヘルパーで10秒間隔、1周のみで進めます。候補数は実機データに依存します。利用条件が未確認な候補、非公式の中継先、契約制限のある局は正式な視聴リストに自動登録しません。

## 明日テレビに接続する時

1. HDMI等で接続し、テレビの入力を切り替えます。
2. Linuxのディスプレイとサウンド設定でテレビ側の映像・HDMI音声を選びます。
3. デスクトップの World TV / START HERE.html をFirefoxで開けば、公式サービスの視聴を試せます。F11で全画面にできます。重要アカウントにはログインしません。
4. Starter.m3u が生成されていれば利用条件と内容を確認し、KodiのIPTV Simple Clientにローカルファイルとして設定して映像・音声を確認します。生成されなければ正式Kodiリストは未完成です。既存設定は維持します。

## 次の作業

公式の視聴条件と実配信の一致を確認した候補だけKodiのローカル試聴リストに登録します。ブラウザーの公式サービスは別の視聴経路として利用します。元のKodi設定・M3Uはまだ変更しません。公開リポジトリには個人情報、フォームURL、実データ、配信URL全文、内部ネットワーク情報を掲載しません。
