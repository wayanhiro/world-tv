# HP COMMAND BOARD

更新：2026-12-03 / 作業26 — 取得済み公式ZIPを一括配置

kodi-sendは未導入でした。追加ツールをインストールせず、作業23で取得済みのKodi Nexus公式配布ZIPをユーザー用アドオンディレクトリに一括配置します。Kodiの起動時のアドオン検出を利用します。Kodi標準のリポジトリ導入とは異なる手動配置で、Kodi側で有効化が必要になる場合があります。内部DB・Unknown sources・既存IPTV・M3U・ルーター設定は変更しません。

## 1. Kodiを正常終了

Kodiで番組表読み込みやインストールが終了している状態で、Power Options → Exitを選択します。以前の強制終了は繰り返しません。終了しなければ次のコードは配置せず止まります。

## 2. まとめて配置・起動

FirefoxでF5。診断用ターミナル（$が表示されている方）で以下をコピーして実行します。

~~~bash
cat > /tmp/worldtv_kodi26.py <<'PY'
from pathlib import Path, PurePosixPath
import os, stat, subprocess, tempfile, zipfile, shutil, time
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
for _ in range(30):
    if not running(): break
    time.sleep(1)
if running(): raise SystemExit("Kodiが終了していません。変更なし。")
if not dest.is_dir() or dest.is_symlink(): raise SystemExit("アドオン配置先を確認してください。変更なし。")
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
        if (dest/i).exists(): raise SystemExit("配置先が変わりました。")
    for i in new:
        shutil.move(str(stage/i),str(dest/i))
        print("配置完了:",i,flush=True)
print("=== 作業26 配置完了 ===",flush=True)
print("既存設定の削除、DB書き換え、外部リポジトリ追加なし。",flush=True)
PY
python3 -m py_compile /tmp/worldtv_kodi26.py &&
python3 -u /tmp/worldtv_kodi26.py &&
{ nohup env XMODIFIERS=@im=none kodi > "$HOME/.local/share/worldtv/kodi-launch26.log" 2>&1 < /dev/null & disown; }
~~~

## 3. Kodiが起動したら

ホーム → Add-ons → Video add-ons に NHK Live が表示されれば開きます。表示されない場合は My add-ons → Video add-ons → NHK Live → Enable（有効化）を確認してください。依存関係エラーが出た場合は設定を無理に変えず、ログを報告してください。

今回はローカル配置なのでKodiが自動で有効化する保証はありません。既存チャンネルの読み込みが終わってから操作します。

再生確認またはエラーをGoogleフォームへ送ります。起動に成功するとターミナルは入力待ちに戻ります。Kodiの起動とターミナルは分離されています。
