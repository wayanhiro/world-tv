# HP COMMAND BOARD

更新：2026-12-03 / 作業23 — NHK Liveと依存パッケージを一括取得

作業22でMITからの取得に成功しました。同じKodi Nexus公式配布ミラーのアドオン一覧からNHK Liveと必須依存関係を取得し、必要なZIPを依存順にまとめます。Kodi、PVR、ルーターは変更しません。

FirefoxでF5、作業21・22で使った診断用ターミナル（$が表示されている方）で実行します。Kodi起動用ターミナルは触りません。

~~~bash
cat > /tmp/worldtv_kodi23.py <<'PY'
import gzip, re, subprocess, tempfile, zipfile
from pathlib import Path, PurePosixPath
import xml.etree.ElementTree as ET
base="https://mirrors.mit.edu/kodi/addons/nexus/"
home=Path.home()
dest=home/"Downloads"/"Kodi-NHK-official"
dest.mkdir(exist_ok=True)
def get(url,p,limit):
    subprocess.run(["curl","--proto","=https","--fail","--silent","--show-error","--connect-timeout","8","--max-time","45","--max-filesize",str(limit),url,"-o",str(p)],check=True)
def ge(a,b):
    return not b or subprocess.run(["dpkg","--compare-versions",a,"ge",b]).returncode==0
def installed(i):
    for root in [home/".kodi/addons",Path("/usr/share/kodi/addons"),Path("/usr/lib/x86_64-linux-gnu/kodi/addons"),Path("/usr/lib/kodi/addons")]:
        p=root/i/"addon.xml"
        if p.is_file():
            return ET.parse(p).getroot().get("version","")
    return ""
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    index=td/"addons.xml.gz"
    get(base+"addons.xml.gz",index,10000000)
    with gzip.open(index,"rb") as f:
        raw=f.read(40000001)
    if len(raw)>40000000: raise RuntimeError("index too large")
    root=ET.fromstring(raw)
    entries={}
    for e in root.findall("addon"):
        i=e.get("id"); v=e.get("version")
        if i and v and (i not in entries or ge(v,entries[i].get("version"))):
            entries[i]=e
    done=set(); active=set(); order=[]
    def visit(i,minimum="",force=False):
        if not re.fullmatch(r"[a-zA-Z0-9_.-]+",i): raise RuntimeError("invalid addon id")
        if i in done: return
        if i in active: raise RuntimeError("dependency cycle: "+i)
        if not force and installed(i) and ge(installed(i),minimum):
            print("既存:",i,installed(i),flush=True); done.add(i); return
        if i.startswith("xbmc.") or i.startswith("kodi."):
            print("Kodi本体提供API:",i,minimum,flush=True); done.add(i); return
        if i not in entries: raise RuntimeError("missing in Nexus index: "+i)
        e=entries[i]; v=e.get("version")
        if not re.fullmatch(r"[a-zA-Z0-9_.+-]+",v) or not ge(v,minimum): raise RuntimeError("invalid version: "+i)
        active.add(i)
        for d in e.findall("./requires/import"):
            if d.get("optional","false")!="true": visit(d.get("addon",""),d.get("version",""))
        active.remove(i)
        if len(order)>=20: raise RuntimeError("dependency limit")
        name=i+"-"+v+".zip"; p=td/name
        get(base+i+"/"+name,p,25000000)
        with zipfile.ZipFile(p) as z:
            if z.testzip() is not None: raise RuntimeError("bad zip "+name)
            if sum(x.file_size for x in z.infolist())>100000000: raise RuntimeError("zip too large")
            for n in z.namelist():
                q=PurePosixPath(n)
                if q.is_absolute() or ".." in q.parts or not q.parts or q.parts[0]!=i: raise RuntimeError("unexpected zip path")
            a=ET.fromstring(z.read(i+"/addon.xml"))
            if a.get("id")!=i or a.get("version")!=v: raise RuntimeError("metadata mismatch "+name)
        target=dest/name
        if target.exists() and target.read_bytes()!=p.read_bytes(): raise RuntimeError("existing zip differs: "+name)
        if not target.exists(): target.write_bytes(p.read_bytes())
        order.append(name); done.add(i)
        print("取得成功:",name,flush=True)
    visit("plugin.video.nhklive",force=True)
    (dest/"INSTALL-ORDER.txt").write_text("\n".join(order)+"\n",encoding="utf-8")
    print("=== インストール順（上から） ===")
    for i,n in enumerate(order,1): print(i,n)
    print("保存先:",dest)
    print("=== 作業23 完了 ===")
PY
python3 -m py_compile /tmp/worldtv_kodi23.py && python3 -u /tmp/worldtv_kodi23.py
~~~

結果をGoogleフォームへ送信します。今回は公式ミラーからの取得とZIP・ID・バージョンの整合性確認までです。独立した署名検証は行っていません。まだKodiへはインストールしていません。KodiのZIP手動インストールには設定変更が必要な場合があるため、自動変更は行いません。既存環境はそのままです。
