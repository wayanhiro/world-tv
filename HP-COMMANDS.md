# HP COMMAND BOARD

更新：2026-12-03 / 作業33 — 旧アドオンを経由しないライブ再生

作業32で旧NHK Liveアドオンが使用するAPIの名前解決エラーを確認しました。アドオンの再インストールは不要です。旧設定を残し、現在公開されている放送局自身の配信候補から、Kodiで開くための試聴ファイルを別フォルダに作ります。旧226枠、PVR、M3U、DB、ルーター、DNSは変更しません。

FirefoxでF5。今のターミナル（$が表示されている方）で以下を実行してください。Kodiは閉じません。

~~~bash
cat > /tmp/worldtv_direct33.py <<'PY'
from pathlib import Path
from urllib.parse import urlsplit
import subprocess, tempfile, html
out=Path.home()/"Desktop"/"World TV"/"33 Direct test"
out.mkdir(parents=True,exist_ok=True)
sources=[
("NHK WORLD-JAPAN","jp","masterpl.hls.nhkworld.jp","/hls/w/live/"),
("DW English","de","dwamdstream102.akamaized.net","/hls/live/2015525/dwstream102/"),
]
def get(url,path,limit):
    return subprocess.run(["curl","--proto","=https","--fail","--silent","--show-error","--connect-timeout","6","--max-time","15","--max-filesize",str(limit),url,"-o",str(path)]).returncode==0
success=[]
with tempfile.TemporaryDirectory() as t:
    t=Path(t)
    for name,country,host,prefix in sources:
        p=t/(country+".m3u")
        if not get("https://raw.githubusercontent.com/iptv-org/iptv/master/streams/"+country+".m3u",p,3000000):
            print(name,": 公開参照ファイル取得失敗",flush=True); continue
        candidates=[]
        for line in p.read_text(errors="replace").splitlines():
            line=line.strip()
            if not line.startswith("https://"): continue
            u=urlsplit(line)
            if u.hostname==host and u.netloc==host and u.path.startswith(prefix) and u.path.endswith(".m3u8") and not u.query and not u.fragment:
                if line not in candidates: candidates.append(line)
        for url in candidates[:3]:
            q=t/"manifest"
            if get(url,q,1000000) and q.read_bytes().lstrip().startswith(b"#EXTM3U"):
                f=out/(name+".strm")
                if not f.exists(): f.write_text(url+"\n",encoding="utf-8")
                if f.read_text().strip()==url:
                    success.append((name,url))
                    print(name,": HLS取得成功・Kodi試聴ファイル作成",flush=True)
                else:
                    print(name,": 既存試聴ファイル維持。別途確認",flush=True)
                break
        else: print(name,": 現在のHLS取得未確認",flush=True)
    if success:
        p=out/"Direct trial.m3u"
        s="#EXTM3U\n"+"".join("#EXTINF:-1,"+n+"\n"+u+"\n" for n,u in success)
        if not p.exists(): p.write_text(s,encoding="utf-8")
links=[
("NHK WORLD-JAPAN","https://www3.nhk.or.jp/nhkworld/en/live_tv/"),
("DW English","https://www.dw.com/en/live-tv/channel-english"),
("ABC News Live (US)","https://abcnews.com/Live"),
("CBS News","https://www.cbsnews.com/live/"),
("NBC News NOW","https://www.nbcnews.com/now"),
("LiveNOW from FOX","https://www.livenowfox.com/live"),
("France 24 English","https://www.france24.com/en/live"),
("Al Jazeera English","https://www.aljazeera.com/live"),
("GMA News","https://www.gmanetwork.com/news/"),
("TVer","https://tver.jp/"),
]
p=out/"Official TV.html"
p.write_text('<!doctype html><meta charset="utf-8"><title>Official TV</title><h1>Official TV</h1><p>公式サイト。日本で提供されている範囲で視聴。</p>'+''.join('<p><a href="'+html.escape(u,quote=True)+'">'+html.escape(n)+'</a></p>' for n,u in links),encoding="utf-8")
print("HLS取得成功局:",len(success))
print("保存先:",out)
print("=== 作業33 完了 ===")
PY
python3 -m py_compile /tmp/worldtv_direct33.py && python3 -u /tmp/worldtv_direct33.py
~~~

## 実際に再生

HLS取得成功と表示された場合はKodiに戻り、ホーム → Videos（左側）→ Files → Add videos → Browse → Home folder → Desktop → World TV → 33 Direct test → OK。ファイル一覧からNHK WORLD-JAPANまたはDW Englishを選択します。メディア情報の種類はNoneで構いません。既存TV/PVR設定とは別の試聴用ソースです。

HLS取得は映像・音声の再生確認ではありません。Kodiで映像と音声が出るか確認します。失敗した場合は公式ブラウザの経路に切り替え、古いアドオンは修理しません。

デスクトップの World TV / 33 Direct test / Official TV.html をFirefoxで開けば、各放送局の公式ページへ移動できます。地域制限・認証・DRMは回避しません。ブラウザリンクはKodiのザッピングとは別です。

結果をGoogleフォームへ送ります。ファイル取得結果に加え、Kodiで実際に再生できた局名があれば記載します。

参照:
https://github.com/iptv-org/iptv/blob/master/streams/jp.m3u
https://github.com/iptv-org/iptv/blob/master/streams/de.m3u
https://github.com/puni2k/NHK_World_XMLTV
