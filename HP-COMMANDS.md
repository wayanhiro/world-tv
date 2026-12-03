# HP COMMAND BOARD

更新：2026-12-03 / 作業20 — Kodiの旧IPTV設定を退避して再起動

Kodiの終了処理が固まり、強制終了したため、古いIPTV設定と番組表キャッシュを退避します。作業18の結果、希望226枠、世界TVのSQLite、既存M3Uは変更しません。Kodiの他の設定も維持します。退避したデータは削除しません。

FirefoxでF5を押し、次の1ブロックをターミナルにコピーして実行してください。

~~~bash
(
set -e
if pgrep -x kodi.bin >/dev/null || pgrep -x kodi >/dev/null; then
    echo "Kodiがまだ動作中です。終了してから実行してください。"
    exit 1
fi
u="$HOME/.kodi/userdata"
if [ ! -d "$u" ]; then
    echo "Kodiの設定フォルダが見つかりません。変更はしていません。"
    exit 1
fi
b=$(mktemp -d "$HOME/.local/share/worldtv/kodi-backup-XXXXXX")
mkdir -p "$b/addon_data" "$b/Database"
if [ -d "$u/addon_data/pvr.iptvsimple" ]; then
    mv "$u/addon_data/pvr.iptvsimple" "$b/addon_data/"
fi
shopt -s nullglob
for f in "$u"/Database/TV*.db* "$u"/Database/Epg*.db*; do
    mv "$f" "$b/Database/"
done
if [ -f "$HOME/.kodi/temp/kodi.log" ]; then
    cp -a "$HOME/.kodi/temp/kodi.log" "$b/kodi-before-restart.log"
fi
echo "旧IPTV設定・キャッシュの退避先: $b"
echo "=== 作業20 Kodi起動 ==="
env XMODIFIERS=@im=none kodi
)
~~~

Kodiが起動したら左下の Add-ons を選びます。Power Options は開きません。

Add-ons → Install from repository → Kodi Add-on repository → Video add-ons → NHK Live → Install → Open

まず映像・音声が出ることを確認します。NHK Liveが一覧にない場合や再生できない場合は、画面を確認して対応します。地域制限は回避せず、外部リポジトリは追加しません。

今回の退避は古いIPTVクライアントの設定とKodi内のTV・EPGキャッシュのみです。原因がEPGだとは確定していません。Kodi内の古いチャンネル表示・お気に入り等が一時的に消えることがありますが、退避先に元データを保持します。世界TVのDBと既存のM3Uは変更しません。退避先から復元する際はKodiを終了し、新しく生成された同名データを別途保存してから戻します。
