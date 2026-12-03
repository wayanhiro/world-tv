# HP COMMAND BOARD

更新：2026-12-03 / 作業21 — Kodiアドオンのインストールエラー確認

Kodiは終了しません。既存のIPTV設定・番組表・M3U・世界TVのDBは変更しません。

FirefoxでF5を押し、次のコードをコピーしてください。Ctrl+Alt+Tで新しいターミナルを開き、Ctrl+Shift+Vで貼り付けてEnter。

~~~bash
echo '=== 作業21 Kodiインストール診断 ==='
grep -iE 'error|failed|dependency|nhk|repository|download' "$HOME/.kodi/temp/kodi.log" | tail -80
echo '=== 作業21 完了 ==='
~~~

表示された結果をいつものGoogleフォームへ送ってください。ログに認証情報や秘密情報が含まれる場合は送信前に除いてください。今回は読み取りのみです。ルーターやKodiの設定は変更しません。
