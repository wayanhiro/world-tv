# HP COMMAND BOARD

更新：2026-12-03 / 作業20 改訂版 — 既存Kodi設定を維持して再起動

以前のKodi終了操作は番組表の読み込み中でした。原因は確定していません。既存のIPTV設定・番組表・M3Uを無効化せず、そのまま使用できる状態を維持します。旧設定の退避（移動）は中止します。

作業18までの結果、希望226枠、世界TVのSQLiteも変更しません。

旧版の作業20（設定を移動するコマンド）を既に実行した場合は、その旨を伝えてください。復元が必要か確認します。まだ実行していなければ以下を使います。

## 1. バックアップをコピーしてKodiを起動

FirefoxでF5を押し、下のコードをコピーします。次の操作もこのページに書いてあります。Kodiを終了して読み直す必要はありません。

~~~bash
(
set -e
if pgrep -x kodi.bin >/dev/null || pgrep -x kodi >/dev/null; then
    echo "Kodiは既に起動中です。二重起動しません。"
    exit 0
fi
u="$HOME/.kodi/userdata"
if [ ! -d "$u" ]; then
    echo "既存設定フォルダが見つかりません。起動前に確認してください。"
    exit 1
fi
# Copy only; do not rename, remove or reset the active files.
b=$(mktemp -d "$HOME/.local/share/worldtv/kodi-preserve-XXXXXX")
mkdir -p "$b/addon_data" "$b/Database"
if [ -d "$u/addon_data/pvr.iptvsimple" ]; then
    cp -a "$u/addon_data/pvr.iptvsimple" "$b/addon_data/"
else
    echo "IPTV Simpleの個別設定フォルダは見つかりません。"
fi
shopt -s nullglob
for f in "$u"/Database/TV*.db* "$u"/Database/Epg*.db* "$u"/Database/Addons*.db*; do
    cp -a "$f" "$b/Database/"
done
for f in "$u"/guisettings.xml "$u"/advancedsettings.xml "$u"/favourites.xml; do
    if [ -f "$f" ]; then cp -a "$f" "$b/"; fi
done
if [ -f "$HOME/.kodi/temp/kodi.log" ]; then
    cp -a "$HOME/.kodi/temp/kodi.log" "$b/kodi-before-restart.log"
fi
echo "バックアップ作成済み: $b"
echo "既存の設定とM3Uは移動・削除していません。"
echo "=== 作業20 改訂版 Kodi起動 ==="
env XMODIFIERS=@im=none kodi
)
~~~

## 2. 起動後

右上に Importing guide from clients が表示されている場合は、まず読み込みを待ちます。読み込み中のExit、電源操作、再起動は避けます。進行状況が長時間変わらず操作にも反応しない場合は、別ターミナルからログを確認します。繰り返し強制終了しません。

起動して操作可能になったら、以前のTVメニューのチャンネル一覧が残っていることを確認できます。以前の設定は削除しません。利用条件が確認できるチャンネルだけ試聴します。

次に左側の Add-ons → Install from repository → Kodi Add-on repository → Video add-ons → NHK Live → Install → Open の順で、実際の映像・音声を確認します。既に導入済みの場合は開くだけです。

重要なアカウントへのログイン、地域制限回避、外部リポジトリの追加は行いません。Kodiの設定変更やPVRリセットは今回は行いません。

Firefoxを確認する必要があれば Alt+Tab で切り替えます。KodiをExitする必要はありません。

強制終了の影響が残っている可能性はあります。今回のバックアップは現在残っている設定のコピーです。強制終了前の完全な状態を保証するものではありません。再度固まった場合は原因をログから切り分け、既存データを残した別環境での試験を検討します。
