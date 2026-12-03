# HP COMMAND BOARD

更新：2026-12-03 / 作業28 — 再起動後のKodiをウィンドウモードで起動

作業27のログではPVR Managerの停止、EPG保存、IPTV Simple Clientの終了が完了していました。最後の記録はXRANDRによる画面モード復元です。画面モード切替が原因の可能性があるため、次回はウィンドウモードで起動します。原因の確定ではありません。

Linuxをメニューから通常再起動します。再起動後、Kodiをまだ開かず、Firefoxでこのページを更新し、新しいターミナルを1つ開いて下記を実行してください。

~~~bash
(
set -e
if pgrep -x kodi.bin >/dev/null || pgrep -x kodi >/dev/null; then
    echo 'Kodiはすでに起動中です。二重起動しません。'
    exit 1
fi
python3 - <<'PY'
from pathlib import Path
import shutil, tempfile, os, re
p=Path.home()/".kodi/userdata/guisettings.xml"
if not p.is_file() or p.is_symlink():
    raise SystemExit("画面設定ファイルが見つかりません。変更なし。")
s=p.read_text(encoding="utf-8")
pattern=r'(<setting\b[^>]*\bid="videoscreen\.screenmode"[^>]*>)[^<]*(</setting>)'
m=list(re.finditer(pattern,s))
if len(m)!=1:
    raise SystemExit("画面モード設定を特定できません。変更なし。")
b=Path(tempfile.mkdtemp(prefix="kodi-window-",dir=Path.home()/".local/share/worldtv"))
shutil.copy2(p,b/p.name)
new=re.sub(pattern,lambda x: re.sub(r'\s+default="true"',"",x.group(1))+"WINDOW"+x.group(2),s,count=1)
import xml.etree.ElementTree as ET
ET.fromstring(new)
q=p.with_name(".guisettings-worldtv.tmp")
with q.open("x",encoding="utf-8") as f: f.write(new)
os.chmod(q,p.stat().st_mode & 0o777)
os.replace(q,p)
print("画面モードのみ変更。バックアップ:",b)
PY
echo '=== 作業28 Kodi起動 ==='
nohup env XMODIFIERS=@im=none kodi > "$HOME/.local/share/worldtv/kodi-launch28.log" 2>&1 < /dev/null &
disown
)
~~~

Kodiがウィンドウで開いたら、既存のTV一覧が残っていることを確認します。旧IPTV・番組表・M3U・世界TV DBは変更しません。作業23のZIPも保持しています。

次はKodiホームのAdd-onsにカーソルを合わせ、右側のEnter add-on browserまたは左上の箱アイコンで管理画面を開きます。Video add-onsに直接移動してしまう場合は、画面を報告してください。同じメニュー操作を繰り返す必要はありません。NHK Liveの導入はまだ行っていません。

ウィンドウモードは切り分けのための一時設定です。今後テレビに接続後、全画面に戻せます。
