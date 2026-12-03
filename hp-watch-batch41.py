#!/usr/bin/env python3
"""Low-priority, guarded candidate testing while Kodi remains in use."""
import csv,json,re,sqlite3,subprocess,sys,tempfile,time,ipaddress,fcntl,os
from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter,defaultdict
H=Path.home(); A=H/".local/share/worldtv/WorldTV-1.2.0"; O=A.parent/"ops"; D=H/"Desktop/World TV"
def read(p):
    with p.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
def geturl(r): return (r.get("url") or r.get("stream_url") or "").strip()
def host(u):
    try: return urlsplit(u).hostname or ""
    except ValueError: return ""
def suffix(h,d): return h==d or h.endswith("."+d)
def valid(u):
    try:
        p=urlsplit(u)
        if p.scheme not in ("http","https") or not p.hostname or p.username or p.password or p.port not in (None,80,443) or p.query or p.fragment: return False
        try: ipaddress.ip_address(p.hostname); return False
        except ValueError: return "." in p.hostname
    except ValueError: return False
def cli(db,*args,**kw): return subprocess.run([sys.executable,"-m","worldtv","--db",str(db),*args],cwd=A,**kw)
def restricted(r):
    return (r.get("rights_status","unreviewed") not in ("","unreviewed","confirmed") or
        r.get("contract_status","unreviewed") not in ("","unreviewed","public") or
        r.get("safety_status","unreviewed") not in ("","unreviewed","reviewed"))
def denied(s): return bool(re.search(r"geo.?block|subscription|pay.per.view|drm|login required|password|token required",s,re.I))
lock=(O/"watch-batch41.lock").open("a")
try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError: raise SystemExit("作業41は既に実行中")
subprocess.run([sys.executable,"-m","worldtv","preflight"],cwd=A,check=True)
wanted=read(D/"15 Priority shortlist.csv")
alts=read(D/"15 Exact HP alternatives.csv")
if len(wanted)!=226 or not alts: raise SystemExit("希望リスト不一致")
ranks={str(r["rank"]):r for r in wanted}
run=Path(tempfile.mkdtemp(prefix="watch41-",dir=D)); (O/"watch41-latest.txt").write_text(str(run)+"\n")
# The original DB is only exported; all probe writes go to a new DB.
cli(A/"tv.sqlite3","export-csv",str(run/"local.csv"),check=True)
local={str(r["stream_id"]):r for r in read(run/"local.csv")}
p36=Path((O/"direct36-latest.txt").read_text().strip())
channels={str(r.get("id")):r for r in json.loads((p36/"channels.json").read_text())}
meta=defaultdict(list)
for r in json.loads((p36/"streams.json").read_text()):
    if r.get("url"): meta[r["url"]].append(r)
# Previously tested URLs: do not spend another run on the same URLs.
previous=set()
for name in ("direct35","direct36","ready37"):
    try:
        p=Path((O/(name+"-latest.txt")).read_text().strip())/"candidates.m3u"
        if p.is_file(): previous.update(l.strip() for l in p.read_text().splitlines() if l.startswith(("https://","http://")))
    except OSError: pass
reach={}
try:
    p=Path((O/"reach17-latest.txt").read_text().strip())
    reach={str(r["stream_id"]):r for r in read(p/"630-candidate-results.csv")}
except OSError: pass
# Common professional delivery infrastructure may be examined for exact free/public
# station matches, but not treated as proof of ownership or authorization.
cdn=("akamaized.net","akamaihd.net","cloudfront.net","fastly.net","wurl.com","wurl.tv","amagi.tv","amagi.com","pluto.tv","plex.tv","samsungtvplus.com","rakuten.tv","broadpeak.io","mediakind.com","bitmovin.com","streamtheworld.com","cdn77.org")
suspect=("rundle.tv","mov3.co","stmify.com","freem3u.xyz","daydreamer-json.cc","alwaysdata.net","onrender.com","dynu.net","fuelmedia.io","vavoo","redge.media")
generic=("youtube.com","facebook.com","wordpress.com","blogspot.com","github.io","wixsite.com","x.com","instagram.com","linktr.ee","vimeo.com")+cdn
# Website/domain relationship is a source lead, not a rights determination.
def official(h,m):
    c=channels.get(str(m.get("channel")),{})
    w=host(c.get("website") or "")
    if w.startswith("www."): w=w[4:]
    return bool(w and not any(suffix(w,g) for g in generic) and suffix(h,w))
rows=[]; counts=Counter(); eligible=defaultdict(list); seen=set()
for a in alts:
    rank=str(a["rank"]); sid=str(a["stream_id"]); w=ranks.get(rank); r=local.get(sid)
    if w is None or r is None: continue
    name=w["name"]; u=geturl(r); h=host(u); cat=str(w.get("category") or "").casefold()
    tags=" ".join(str(r.get(k) or "") for k in ("name","rights_status","contract_status","safety_status"))+" "+str(a.get("name") or "")
    rr=reach.get(sid,{})
    entries=meta.get(u,[])
    public_fast=("fast" in cat or bool(re.search(r"\b(pluto|plex|fast)\b",name,re.I)) or bool(re.search(r"\bMTV (Catfish|Dating|Jersey Shore|Teen Mom|Ridiculousness|The Hills)\b",name,re.I)))
    free_news=bool(re.search(r"\b(news|weather|world-japan|red bull tv)\b",name,re.I))
    cable=("cable" in cat or bool(re.search(r"\b(HBO|Cinemax|ESPN|DAZN|Sky Sports|Digi Sport|Prima Sport|Discovery|Disney Channel|Nickelodeon|Cartoon Network)\b",name,re.I)))
    review_ok=(r.get("rights_status"),r.get("contract_status"),r.get("safety_status"))==("confirmed","public","reviewed")
    own=any(official(h,m) for m in entries)
    pro_cdn=any(suffix(h,d) for d in cdn)
    reason=""
    if restricted(r) or denied(tags) or any(denied(str(m.get("labels"))+" "+str(m.get("title"))) for m in entries) or rr.get("review")=="known_restriction": reason="known_restriction"
    elif not valid(u): reason="url_review"
    elif any(m.get("referrer") or m.get("user_agent") for m in entries): reason="custom_headers_required"
    elif u in previous or r.get("status")=="success": reason="previous_test"
    elif any(s in h for s in suspect): reason="suspect_relay_review"
    elif review_ok: reason="eligible_reviewed"
    elif own: reason="eligible_owner_domain"
    elif entries and pro_cdn and (public_fast or free_news or not cable): reason="eligible_public_candidate"
    elif not cable and (public_fast or free_news or cat in ("us","jp","english","ph","other") or any(x in cat for x in ("terrestrial","public","ground","地上","民放","fast"))):
        # Technical-only test of a listed free-broadcast candidate.
        # Unknown source is not an authorization or publishing decision.
        reason="eligible_unreviewed_free_candidate"
    else: reason="source_review"
    counts[reason]+=1
    rows.append([rank,name,sid,h,reason,rr.get("result","")])
    if reason.startswith("eligible") and u not in seen:
        seen.add(u); eligible[rank].append((rank,name,sid,u,reason))
with (run/"selection.csv").open("w",encoding="utf-8",newline="") as f:
    w=csv.writer(f); w.writerow(["rank","name","original_id","host","decision","previous_head"]); w.writerows(rows)
print("候補選定内訳:",dict(counts),flush=True)
# One candidate per wanted slot first. Up to six per slot, 180 new probes total.
keys=sorted(eligible,key=int)
queue=[eligible[k][j] for j in range(6) for k in keys if len(eligible[k])>j][:180]
print("試験対象:",len(queue),"希望枠:",len(keys),flush=True)
db=run/"trial.sqlite3"; lookup={}
if queue:
    # Preserve all source/restriction metadata in a consistent local snapshot.
    original=A/"tv.sqlite3"
    with sqlite3.connect(original.as_uri()+"?mode=ro",uri=True,timeout=15) as source, sqlite3.connect(db) as target:
        source.backup(target)
    for i,row in enumerate(queue,1):
        lookup[f"WT41_{i:03d}"]=row
    ids={t:row[2] for t,row in lookup.items()}
else: ids={}
total=Counter(); failures=0; family=Counter(); started=time.monotonic(); successes=set()
with (run/"results.csv").open("w",encoding="utf-8",newline="") as f:
    w=csv.writer(f); w.writerow(["rank","name","original_id","host","source_evidence","technical_status"]); f.flush()
    for i,(title,row) in enumerate(lookup.items(),1):
        if time.monotonic()-started>180*60 or failures>=12: print("時間・連続失敗上限",flush=True); break
        rank,n,orig,u,e=row; h=host(u)
        if rank in successes: status="alternate_not_needed"
        elif family[h]>=3: status="host_failure_limit"
        else:
            print(f"[{i}/{len(queue)}] {rank} {n}",flush=True)
            try:
                with sqlite3.connect(db) as con:
                    baseline=con.execute("SELECT COALESCE(MAX(rowid),0) FROM checks").fetchone()[0]
                cli(db,"probe","--retry","--stream-id",str(ids[title]),"--limit","1","--confirm-isolation",timeout=65,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                with sqlite3.connect(db) as con:
                    z=con.execute("SELECT status FROM checks WHERE stream_id=? AND rowid>? ORDER BY rowid DESC LIMIT 1",(ids[title],baseline)).fetchone()
                status=str(z[0]) if z else "no_result"
            except subprocess.TimeoutExpired: status="timeout"
            if status=="success": successes.add(rank); failures=0; family[h]=0
            else: failures+=1; family[h]+=1
            # Allow playback to take priority; no parallel decoders.
            time.sleep(4)
        w.writerow([rank,n,orig,h,e,status]); f.flush(); total[status]+=1
        print("結果:",status,flush=True)
print("検証集計:",dict(total),flush=True)
print("新規技術成功枠:",len(successes),flush=True)
print("成功局:",", ".join(ranks[k]["name"] for k in sorted(successes,key=int)),flush=True)
print("保存先:",run,flush=True)
print("未確認配信は試験のみ。PVRへの登録・権利確認は行っていません。",flush=True)
print("=== 作業41 完了 ===",flush=True)
