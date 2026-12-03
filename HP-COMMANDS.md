# HP COMMAND BOARD

更新：2026-12-03 / 作業30 — 終了フリーズの記録・復旧・NHK Live一括配置

ウィンドウモードでもExit後に終了しないため、ログを保存し、終了処理を確認してKodiのみ停止した上で、取得済みの公式配布ZIP 7個をまとめて配置します。既存IPTV設定、M3U、番組表、世界TVのDBは変更しません。Kodiの内部DBも直接編集しません。手動配置のため有効化が必要になる場合があります。

## 操作

Exitはすでに押しているので、もう押しません。Firefoxへ切り替えてF5。現在のターミナル（$ が出ているもの）で以下を1回実行します。ログ保存、Kodiの停止、ZIP配置、再起動をまとめて実行します。ログに終了処理の記録がなければ、強制終了せず停止します。

~~~bash
cat > /tmp/worldtv_kodi30.py <<'PY'
from pathlib import Path, PurePosixPath
import stat, subprocess, tempfile, zipfile, shutil, time
import xml.etree.ElementTree as ET
home=Path.home()
src=home/"Downloads"/"Kodi-NHK-official"
dest=home/".kodi"/"addons"
packages=[
("script.module.certifi","2023.5.7"),
("script.module.chardet","5.1.0"),
("script.module.idna","3.10.0"),
("script.module.urllib3","2.2.3"),
("script.module.requests","2.31.0"),
("script.module.t1mlib","4.0.9"),
("plugin.video.nhklive","4.0.11")]
def running():
    return any(subprocess.run(["pgrep","-x",p],stdout=subprocess.DEVNULL).returncode==0 for p in ("kodi","kodi.bin"))
if running():
    log=home/".kodi/temp/kodi.log"
    if not log.is_file(): raise SystemExit("ログなし。停止せず終了。")
    b=Path(tempfile.mkdtemp(prefix="kodi-exit30-",dir=home/".local/share/worldtv"))
    shutil.copy2(log,b/"kodi.log")
    lines=log.read_text(errors="replace").splitlines()
    print("終了ログ保存:",b,flush=True)
    print("\n".join(lines[-25:]),flush=True)
    # Only stop a process for which a shutdown was already requested.
    if not any("Stopping the application" in line for line in lines):
        raise SystemExit("終了開始を確認できません。変更なし。")
    subprocess.run(["pkill","-TERM","-x","kodi.bin"],check=False)
    for _ in range(10):
        if not running(): break
        time.sleep(1)
    if running():
        print("Kodiのみ強制終了",flush=True)
        subprocess.run(["pkill","-KILL","-x","kodi.bin"],check=False)
        for _ in range(5):
            if not running(): break
            time.sleep(1)
    if running(): raise SystemExit("Kodiが残っています。配置せず停止。")
if not dest.is_dir() or dest.is_symlink(): raise SystemExit("配置先要確認。変更なし。")
with tempfile.TemporaryDirectory(prefix=".worldtv-stage-",dir=dest.parent) as tmp:
    stage=Path(tmp)
    new=[]
    for i,v in packages:
        p=src/(i+"-"+v+".zip")
        target=dest/i
        if target.exists() or target.is_symlink():
            if target.is_symlink() or not (target/"addon.xml").is_file():
                raise SystemExit("既存フォルダ要確認: "+i)
            e=ET.parse(target/"addon.xml").getroot()
            if e.get("id")!=i or e.get("version")!=v:
                raise SystemExit("既存バージョンを保護して停止: "+i)
            print("既存を維持:",i,v,flush=True)
            continue
        with zipfile.ZipFile(p) as z:
            if sum(x.file_size for x in z.infolist())>100000000: raise ValueError("zip too large")
            for x in z.infolist():
                q=PurePosixPath(x.filename)
                mode=(x.external_attr>>16)&0xffff
                if q.is_absolute() or ".." in q.parts or not q.parts or q.parts[0]!=i or stat.S_ISLNK(mode):
                    raise ValueError("unexpected archive path")
            if z.testzip() is not None: raise ValueError("damaged ZIP")
            e=ET.fromstring(z.read(i+"/addon.xml"))
            if e.get("id")!=i or e.get("version")!=v: raise ValueError("metadata mismatch")
            z.extractall(stage)
        new.append(i)
    if running(): raise SystemExit("Kodiが再起動しました。変更なし。")
    for i in new:
        if (dest/i).exists() or (dest/i).is_symlink(): raise SystemExit("配置先が変わりました。")
    for i in new:
        shutil.move(str(stage/i),str(dest/i))
        print("配置完了:",i,flush=True)
print("=== 作業30 配置完了 ===",flush=True)
PY
python3 -m py_compile /tmp/worldtv_kodi29.py &&
python3 -u /tmp/worldtv_kodi29.py &&
{ nohup env XMODIFIERS=@im=none kodi > "$HOME/.local/share/worldtv/kodi-launch30.log" 2>&1 < /dev/null & disown; }
~~~

## 起動後

ホームのAdd-ons → Video add-onsでNHK Liveを開きます。見つからなければMy add-ons → Video add-ons → NHK Live → Enableを確認します。再生できるかは未確認です。

映像・音声が出るか、または表示されたエラーを報告してください。今回の終了ログも含め、コードの結果をGoogleフォームに送ってください。強制終了によるKodi側の未保存データの損失は完全には否定できません。既存設定を初期化しないでください。Unknown sourcesを変更する必要はありません。
