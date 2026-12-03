#!/usr/bin/env python3
import csv,html,ipaddress,json,re,shutil,sqlite3,subprocess,sys,tempfile,time
from pathlib import Path
from collections import Counter,defaultdict
from urllib.parse import urlsplit
H=Path.home(); A=H/".local/share/worldtv/WorldTV-1.2.0"; O=A.parent/"ops"; D=H/"Desktop/World TV"
subprocess.run([sys.executable,"-m","worldtv","preflight"],cwd=A,check=True)
prev=Path((O/"direct36-latest.txt").read_text().strip())
run=Path(tempfile.mkdtemp(prefix="ready37-",dir=D)); (O/"ready37-latest.txt").write_text(str(run)+"\n")
trial=run/"Kodi trial"; trial.mkdir()
def host(u):
    try: return urlsplit(u).hostname or ""
    except ValueError: return ""
def valid(u,domains):
    try:
        v=urlsplit(u)
        return v.scheme=="https" and v.hostname and v.netloc==v.hostname and not v.query and not v.fragment and v.path.lower().endswith(".m3u8") and any(v.hostname==d or v.hostname.endswith("."+d) for d in domains)
    except ValueError: return False
def get(u,p):
    return subprocess.run(["curl","--proto","=https","--fail","--silent","--show-error","--connect-timeout","8","--max-time","30","--max-filesize","3000000",u,"-o",str(p)]).returncode==0
rules=[
("NHK WORLD-JAPAN",["NHKWorldJapan.jp"],["hls.nhkworld.jp"],"https://www3.nhk.or.jp/nhkworld/en/live_tv/"),
("ABC News Live",["ABCNews.us","ABCNewsLive.us"],["abcnews.com","abcnews-streams.akamaized.net","abcnews-livestreams.akamaized.net"],"https://abcnews.com/Live"),
("CBS News 24/7",["CBSNews.us","CBSNews24x7.us"],["cbsnews.com","cbsnews.akamaized.net"],"https://www.cbsnews.com/live/"),
("NBC News NOW",["NBCNewsNow.us"],["nbcnews.com","nbcnewsdigital-static.nbcuni.com"],"https://www.nbcnews.com/now"),
("LiveNOW from FOX",["LiveNOWfromFOX.us","LiveNowFox.us"],["livenowfox.com","fox.com"],"https://www.livenowfox.com/live"),
("FOX Weather",["FOXWeather.us"],["foxweather.com","fox.com"],"https://www.foxweather.com/"),
("Bloomberg Television",["BloombergTV.us","BloombergTelevision.us"],["bloomberg.com","bloomberg.tv"],"https://www.bloomberg.com/live"),
("Bloomberg Originals",["BloombergOriginals.us"],["bloomberg.com"],"https://www.bloomberg.com/originals"),
("PBS NewsHour",["PBSNewsHour.us"],["pbs.org"],"https://www.pbs.org/newshour/"),
("ABC News Australia",["ABCNews.au"],["abc.net.au","abc-news-dmd-streams-1.akamaized.net"],"https://www.abc.net.au/news/"),
("CBC News",["CBCNewsNetwork.ca","CBCNews.ca"],["cbc.ca"],"https://www.cbc.ca/news"),
("CityNews",["CityNews.ca"],["citynews.ca","citynewsregional.akamaized.net"],"https://toronto.citynews.ca/"),
("Sky News International",["SkyNewsInternational.uk","SkyNews.uk"],["sky.com","skycdp.com"],"https://news.sky.com/"),
("GB News",["GBNews.uk"],["gbnews.com","gbnews.uk","live-gbnews.simplestreamcdn.com"],"https://www.gbnews.com/"),
("DW English",["DW.de@English","DWEnglish.de","DeutscheWelleEnglish.de"],["dw.com","dwamdstream102.akamaized.net"],"https://www.dw.com/en/live-tv/channel-english"),
("France 24 English",["France24.fr@English","France24English.fr"],["france24.com"],"https://www.france24.com/en/live"),
("Al Jazeera English",["AlJazeera.qa@English","AlJazeeraEnglish.qa"],["aljazeera.com","live-hls-web-aje.getaj.net"],"https://www.aljazeera.com/video/live/"),
("CNA",["CNA.sg","ChannelNewsAsia.sg"],["channelnewsasia.com","mediacorp.sg"],"https://www.channelnewsasia.com/"),
("GMA News",["GMANewsTV.ph","GMANews.ph"],["gmanetwork.com"],"https://www.gmanetwork.com/news/"),
("PTV Philippines",["PTV4.ph","PTV.ph"],["ptvnews.ph","ptv.ph"],"https://ptvnews.ph/"),
("Red Bull TV",["RedBullTV.at"],["redbull.com","redbull.tv"],"https://www.redbull.com/int-en/tv"),
("Euronews English",["Euronews.fr@English","EuronewsEnglish.fr"],["euronews.com"],"https://www.euronews.com/live"),
("Weathernews",["Weathernews.jp"],["weathernews.jp","rch01e-alive-hls.akamaized.net"],"https://weathernews.jp/"),
]
byid={i.casefold():(n,hs) for n,ids,hs,page in rules for i in ids}
success={}; seen=set()
for p in sorted((prev/"Kodi trial").glob("*.strm")):
    u=p.read_text().strip(); n=re.sub(r"^\d+ ","",p.stem)
    if u.startswith("https://"):
        success[n]=u; seen.add(u); shutil.copy2(p,trial/p.name)
print("引継ぎ技術成功局:",len(success),flush=True)
links=[("Rチャンネル（日本の無料テレビ）","https://channel.rakuten.co.jp/"),("Plex ライブTV（日本向け）","https://www.plex.tv/ja/live-tv-channels/"),("TVer","https://tver.jp/"),("ABEMA","https://abema.tv/"),("France 24 日本での視聴案内","https://howtowatch.france24.com/en/country/japan/")]+[(n,p) for n,ids,hs,p in rules]
def publish():
    p=trial/"Technical trial.m3u"; q=p.with_suffix(".tmp")
    q.write_text("#EXTM3U\n"+"".join("#EXTINF:-1,"+n+"\n"+u+"\n" for n,u in success.items()),encoding="utf-8"); q.replace(p)
    cards="".join('<a href="'+html.escape(u,quote=True)+'">'+html.escape(n)+'</a>' for n,u in links)
    page='<!doctype html><meta charset="utf-8"><title>World TV</title><style>body{background:#101820;color:white;font:20px system-ui;margin:24px}a{display:block;padding:18px;color:white;background:#263746;border-radius:10px;text-decoration:none}a:focus{outline:4px solid #7edbff}.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}</style><h1>WORLD TV</h1><p>公式サイト・サービス。日本での視聴可否は実機で確認。Kodiの試聴用ファイルは同じフォルダの Kodi trial にあります。NHK以外のKodi実再生は未確認です。</p><h2>技術成功局</h2><ul>'+"".join("<li>"+html.escape(n)+"</li>" for n in success)+'</ul><h2>公式視聴ページ・放送局サイト</h2><div class="grid">'+cards+'</div>'
    (run/"START TV.html").write_text(page,encoding="utf-8")
publish()
# Preserve previous tests; do not repeat exact old failed URLs.
for p in [prev/"candidates.m3u"]:
    if p.is_file():
        seen.update(l.strip() for l in p.read_text().splitlines() if l.startswith("https://"))
candidates=[]; per=Counter()
def add(n,u,hs,src):
    if valid(u,hs) and u not in seen and per[n]<5:
        seen.add(u); per[n]+=1; candidates.append((n,u,src))
# Independent catalog. Ignore all unmatched entries and access-controlled sources.
for section in ("usa","uk","canada","australia","japan","philippines","zz_news_en"):
    p=run/(section+".md")
    if not get("https://raw.githubusercontent.com/Free-TV/IPTV/master/lists/"+section+".md",p):
        print("参照索引なし:",section,flush=True); continue
    for line in p.read_text(errors="replace").splitlines():
        if not line.lstrip().startswith("|"): continue
        cells=line.strip().strip("|").split("|")
        if len(cells)<5: continue
        rule=byid.get(cells[-1].strip().strip(chr(96)).casefold())
        if not rule or re.search(r"geo.?block|subscription|pay.per.view|drm",line,re.I): continue
        for u in re.findall(r"\]\((https://[^)\s]+)\)",cells[2]):
            add(rule[0],u,rule[1],"Free-TV public news index")
p=prev/"streams.json"
if p.is_file():
    for s in json.loads(p.read_text()):
        if not isinstance(s,dict) or s.get("referrer") or s.get("user_agent"): continue
        cid=str(s.get("channel") or ""); fid=str(s.get("feed") or "")
        if re.search(r"geo.?block|subscription|pay.per.view|drm|login required",str(s.get("labels"))+" "+str(s.get("title")),re.I): continue
        rule=byid.get((cid+"@"+fid).casefold()) or byid.get(cid.casefold())
        if rule: add(rule[0],str(s.get("url") or ""),rule[1],"current public index")
add("France 24 English","https://live.france24.com/hls/live/2037218-b/F24_EN_HI_HLS/master_5000.m3u8",("france24.com",),"public CDN candidate")
add("Al Jazeera English","https://live-hls-web-aje.getaj.net/AJE/index.m3u8",("live-hls-web-aje.getaj.net",),"public CDN candidate")
add("ABC News Live","https://abcnews-streams.akamaized.net/hls/live/2023560/abcnewshudson1/master.m3u8",("abcnews-streams.akamaized.net",),"public CDN candidate")
groups=defaultdict(list)
for row in candidates: groups[row[0]].append(row)
ordered=[g[j] for j in range(5) for g in groups.values() if len(g)>j][:100]
print("新規候補:",len(ordered),"候補局:",len(groups),flush=True)
db=run/"trial.sqlite3"; lookup={}
def cli(*a,**kw): return subprocess.run([sys.executable,"-m","worldtv","--db",str(db),*a],cwd=A,**kw)
if ordered:
    p=run/"candidates.m3u"
    with p.open("w",encoding="utf-8") as f:
        f.write("#EXTM3U\n")
        for j,row in enumerate(ordered,1):
            t=f"WT37_{j:03d}"; lookup[t]=row
            f.write(f'#EXTINF:-1 tvg-id="{t}",{t}\n{row[1]}\n')
    cli("import-m3u",str(p),"--source","public-news-candidate",check=True)
    cli("export-csv",str(run/"map.csv"),check=True)
    with (run/"map.csv").open(encoding="utf-8-sig",newline="") as f: ids={r["name"]:r["stream_id"] for r in csv.DictReader(f) if r["name"] in lookup}
    if len(ids)!=len(lookup): raise SystemExit("試験DB照合不一致")
else: ids={}
total=Counter(); failures=0; started=time.monotonic()
with (run/"results.csv").open("w",encoding="utf-8",newline="") as f:
    w=csv.writer(f); w.writerow(["name","host","source","technical_status"])
    for j,(t,(n,u,src)) in enumerate(lookup.items(),1):
        if time.monotonic()-started>120*60 or failures>=10: print("安全停止",flush=True); break
        print(f"[{j}/{len(lookup)}] {n}",flush=True)
        try:
            cli("probe","--retry","--stream-id",str(ids[t]),"--limit","1","--confirm-isolation",timeout=65,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            with sqlite3.connect(db) as con: row=con.execute("SELECT status FROM checks WHERE stream_id=? ORDER BY rowid DESC LIMIT 1",(ids[t],)).fetchone()
            status=str(row[0]) if row else "no_result"
        except subprocess.TimeoutExpired: status="timeout"
        if status=="success":
            failures=0
            if n not in success:
                success[n]=u
                fname=re.sub(r'[\\/:*?"<>|\r\n]','_',n)+".strm"
                (trial/fname).write_text(u+"\n",encoding="utf-8")
                publish()
        else: failures+=1
        total[status]+=1; w.writerow([n,host(u),src,status]); f.flush()
        print("結果:",status,flush=True); time.sleep(3)
shortcut=D/"START TV 37.html"
if not shortcut.exists():
    shortcut.write_text('<!doctype html><meta charset="utf-8"><meta http-equiv="refresh" content="0;url='+html.escape(run.name,quote=True)+'/START%20TV.html">',encoding="utf-8")
print("結果集計:",dict(total),flush=True)
print("技術成功局合計:",len(success),flush=True)
print("成功局:",", ".join(success),flush=True)
print("公式ページ・サービスリンク:",len(links),flush=True)
print("保存先:",run,flush=True)
print("=== 作業37 完了 ===",flush=True)
