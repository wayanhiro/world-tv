# HP COMMAND BOARD

更新：2026-12-03 / 作業22 — Kodi公式アドオンの配布サーバー切り替え試験

作業21で certifi 2023.5.7 のドイツ配布サーバーへの通信がタイムアウトしました。別のKodi配布ミラーから同じパッケージを取得します。Kodi本体、既存IPTV設定、ルーター、未知のソースの許可設定は変更しません。

Kodiを起動しているターミナルには触りません。作業21に使用した診断用ターミナル（$が表示されている方）で以下を実行します。

~~~bash
(
set -e
echo '=== 作業22 公式パッケージ取得 ==='
t=$(mktemp -d)
trap 'rm -rf "$t"' EXIT
p=script.module.certifi-2023.5.7.zip
rel="addons/nexus/script.module.certifi/$p"
for base in https://mirrors.mit.edu/kodi https://kde.mirror.garr.it/kodi; do
    echo "取得元: $base"
    if curl --proto '=https' --fail --silent --show-error --connect-timeout 8 --max-time 25 --max-filesize 10000000 "$base/$rel" -o "$t/$p" &&
       python3 -m zipfile -t "$t/$p"; then
        echo '取得成功'
        sha256sum "$t/$p"
        mkdir -p "$HOME/Downloads"
        cp -n "$t/$p" "$HOME/Downloads/$p"
        echo "保存先: $HOME/Downloads/$p"
        echo '=== 作業22 完了 ==='
        exit 0
    fi
done
echo '両方の配布ミラーで取得できませんでした。'
echo '=== 作業22 完了 ==='
exit 1
)
~~~

取得成功なら、結果をフォームへ送ります。ZIPはまだインストールしていません。次は公式配布ファイルの内容と取得元を確認した上で、依存アドオンを導入します。取得失敗ならネットワーク側を切り分けます。第三者リポジトリの追加やセキュリティ設定解除は行いません。

参考: https://kodi.wiki/view/Mirrors
