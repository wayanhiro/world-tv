# HP COMMAND BOARD

更新：2026-12-03 / 作業18 — 接続成功候補の実再生準備

作業17の結果を使用します。固定226枠・630代替候補の範囲は変更しません。終了済みの作業17を再起動しません。既知の制限、認証、DRM、安全遮断は回避しません。既存の隔離設定を維持し、Kodiは技術試験の間は閉じておきます。

## 1. この1ブロックを実行

~~~bash
cd ~/.local/share/worldtv/WorldTV-1.2.0 &&
python3 -m worldtv preflight &&
cat > /tmp/worldtv_play18.py <<'PY'
import csv, sys, re, tempfile, subprocess
from pathlib import Path
from collections import Counter, defaultdict
from urllib.parse import urlsplit

app=Path.cwd()
ops=app.parent/"ops"
db=app/"tv.sqlite3"
out=Path.home()/"Desktop"/"World TV"
previous=Path((ops/"reach17-latest.txt").read_text().strip())
def read(p):
    with p.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
def save(p,head,rows):
    with p.open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f)
        w.writerow(head)
        for row in rows:
            cells=[" ".join(str(v or "").split()) for v in row]
            w.writerow(["'"+s if s.startswith(("=","+","-","@")) else s for s in cells])
short=read(out/"15 Priority shortlist.csv")
alts=read(previous/"630-candidate-results.csv")
if len(short)!=226 or len(alts)!=630:
    sys.exit("固定リストとの不一致。通信は開始しません。")
ranks={r["rank"]:r for r in short}
if any(a["rank"] not in ranks for a in alts):
    sys.exit("順位の不一致。通信は開始しません。")
ps=subprocess.run(["ps","-eo","args"],capture_output=True,text=True,check=True).stdout
if any("hp_repeat.py run " in line and "python3 " in line for line in ps.splitlines()):
    sys.exit("以前の技術試験が実行中です。")
run=Path(tempfile.mkdtemp(prefix="play18-",dir=out))
(ops/"play18-latest.txt").write_text(str(run)+"\n",encoding="utf-8")
with tempfile.TemporaryDirectory() as t:
    p=Path(t)/"fresh.csv"
    subprocess.run([sys.executable,"-m","worldtv","--db",str(db),"export-csv",str(p)],check=True)
    ids={a["stream_id"] for a in alts}
    local={r["stream_id"]:r for r in read(p) if r["stream_id"] in ids}
def parsed(r):
    try:
        u=urlsplit(r.get("url") or r.get("stream_url") or "")
        if u.scheme not in ("http","https") or not u.hostname or u.port not in (None,80,443) or u.username is not None or u.password is not None or u.query or u.fragment:
            return None
        return u
    except ValueError:
        return None
def reviewed(r):
    return (r.get("rights_status"),r.get("contract_status"),r.get("safety_status"))==("confirmed","public","reviewed")
def restricted(r):
    return r.get("rights_status") not in ("confirmed","unreviewed") or r.get("contract_status") not in ("public","unreviewed") or r.get("safety_status") not in ("reviewed","unreviewed") or any(x in (r.get("name") or "").casefold() for x in ("geo-blocked","geoblocked","geo blocked","subscription","pay-per-view","drm"))
# Only explicit owner-domain and station matches, not a generic CDN or relay.
rules=[
("NHK WORLD-JAPAN",r"nhk world.japan",("nhkworld.jp","nhk.or.jp","nhkworld.webcdn.stream.ne.jp","nhkworld-tv.akamaized.net")),
("ABC News Australia",r"abc news.*australia",("abc.net.au","abc-news-dmd-streams-1.akamaized.net")),
("ABC News US",r"abc news live",("abcnews.com","abcnewsstream-f.akamaihd.net")),
("CBS News",r"cbs news|cbsn",("cbsnews.com",)),
("NBC News NOW",r"nbc news now",("nbcnews.com",)),
("PBS News",r"pbs news|newshour",("pbs.org",)),
("LiveNOW FOX",r"livenow",("livenowfox.com",)),
("Sky News",r"sky news",("sky.com","skynewsau-live.akamaized.net")),
("CityNews",r"citynews",("citynews.ca","citynewsregional.akamaized.net")),
("France 24",r"france ?24",("france24.com",)),
("DW",r"\bdw\b|deutsche welle",("dw.com",)),
("Al Jazeera English",r"al jazeera.*english",("aljazeera.com",)),
("RTVE 24h",r"24 horas",("rtve.es",)),
("CNA",r"\bcna\b|channel newsasia",("channelnewsasia.com",)),
("GMA News",r"gma.*news",("gmanetwork.com",)),
("Red Bull TV",r"red bull",("redbull.com","redbull.tv")),
]
def source(r,u):
    for label,pat,domains in rules:
        if re.search(pat,r.get("name",""),re.I) and any(u.hostname==d or u.hostname.endswith("."+d) for d in domains):
            return label
    return ""
report=[]
eligible=defaultdict(list)
reused=set()
for a in alts:
    rank=a["rank"];sid=a["stream_id"]
    if a.get("review")=="previous_technical_success":
        reused.add(rank)
    if a.get("result")!="http" or not a.get("http","").startswith("2"): continue
    r=local.get(sid,{})
    u=parsed(r)
    typ=a.get("content_type","")
    kind=typ.casefold()
    state="source_review_required"
    label=""
    if not r or not u or restricted(r):
        state="not_eligible"
    elif "html" in kind or "json" in kind:
        state="web_or_metadata_not_media"
    else:
        label=source(r,u)
        if reviewed(r):
            state="reviewed"
        elif label and ("mpegurl" in kind or "video/" in kind or u.path.lower().endswith((".m3u8",".ts",".mp4"))):
            state="owner_association_technical_candidate"
        if state in ("reviewed","owner_association_technical_candidate") and rank not in reused:
            eligible[rank].append((sid,state,label,u))
    report.append((rank,ranks[rank]["name"],sid,a.get("host",""),typ,state,label))
save(run/"Reachable candidates.csv",["rank","wanted","stream_id","host","content_type","decision","source"],report)
# Avoid probing a shared URL more than once; prefer an already reviewed entry.
selected=[]
seen=set()
for rank in sorted(eligible,key=int):
    for sid,state,label,u in sorted(eligible[rank],key=lambda x:(x[1]!="reviewed",int(x[0]))):
        if u.geturl() in seen: continue
        seen.add(u.geturl())
        selected.append(sid)
        break
print("=== 作業18 準備結果 ===",flush=True)
print("接続成功の候補行:",len(report))
print("該当希望枠:",len({x[0] for x in report}))
print("候補分類:",dict(Counter(x[5] for x in report)))
print("今回の技術試験:",len(selected),flush=True)
# Use installed verification safeguards, do not replace them with raw media downloads.
checks={}
rc=0
if selected:
    idsfile=run/"ids.txt"
    idsfile.write_text("".join(s+"\n" for s in selected),encoding="ascii")
    p=subprocess.run([sys.executable,str(ops/"hp_repeat.py"),"run",str(db),str(idsfile),str(run/"results"),"--once","--gap-seconds","10","--confirm-isolation"])
    rc=p.returncode
    f=run/"results/checks.csv"
    if f.is_file():
        checks={x["stream_id"]:x["status"] for x in read(f)}
else:
    print("配信元と利用条件を確認できる新規動画候補がありません。技術試験を強行しません。",flush=True)
save(run/"Test results.csv",["stream_id","status"],[(s,checks.get(s,"not_tested")) for s in selected])
# Reuse only reviewed technical successes, never silently mark rights or Kodi playback.
lines=["#EXTM3U"]
used=set()
for a in alts:
    sid=a["stream_id"];rank=a["rank"]
    r=local.get(sid,{})
    u=parsed(r)
    success=a.get("review")=="previous_technical_success" or checks.get(sid)=="success"
    if not success or not u or not reviewed(r) or restricted(r) or rank in used: continue
    used.add(rank)
    name=" ".join(ranks[rank]["name"].split())
    lines.extend(['#EXTINF:-1 group-title="World TV trial",'+name,u.geturl()])
if used:
    (run/"Reviewed trial.m3u").write_text("\n".join(lines)+"\n",encoding="utf-8")
print("=== 作業18 結果 ===")
print("技術試験結果:",dict(Counter(checks.values())),"未実施:",len(selected)-len(checks),"終了コード:",rc)
print("利用条件確認済み試聴M3U:",len(used))
print("接続成功候補の局名・配信元・応答形式（URL全文なし）:")
for rank,name,sid,host,typ,state,label in report:
    print(rank,name,sid,host,typ,state,checks.get(sid,""))
print("=== 作業18 完了 ===",flush=True)
PY
python3 -m py_compile /tmp/worldtv_play18.py &&
systemd-inhibit --what=sleep:idle --mode=block --who=WorldTV python3 -u /tmp/worldtv_play18.py
~~~

「作業18 結果」から最後までを非公開フォームに送ります。新規試験件数は現物データに依存します。候補が0件なら早く終了します。元の226枠は削除しません。既知の制限を回避したり不明な中継配信を無差別に再生したりしません。

## 2. Kodiで実際の視聴を開始する

作業18の終了後、Kodiを起動します。既存のM3U設定は変更しません。

アドオン → リポジトリからインストール → Kodi Add-on repository → ビデオアドオン → NHK Live → インストール → 開く。

NHK WORLD-JAPANの映像と音声を確認してください。次に同じ公式リポジトリから NewsON、Red Bull TV、Pluto TV を探せます。Kodi 20のリポジトリ掲載は確認していますが、日本での再生可否・現行サービスとの互換性は未確認です。提供地域・契約条件を守り、利用できない場合は回避せず別の公式サービスを使います。不明なZIPや外部リポジトリは追加しません。

参考:
https://kodi.wiki/view/Add-on:NHK_Live
https://mirrors.kodi.tv/addons/nexus/

この方法はPVRで全226局をザッピングできることとは別です。Reviewed trial.m3u が作成された場合は既存の設定を保存したうえで試聴に利用できます。利用条件確認済みが0なら作成されません。
