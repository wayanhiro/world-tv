# HP COMMAND BOARD

更新：2026-12-03 / 作業32 — NHK Live起動エラーの原因確認

7個のアドオン配置とKodiによるNHK Liveの認識・有効化に成功しました。NHK Liveを開いた際のエラーについて、Pythonの例外全文と依存アドオンの有効化状態を取得します。Kodiは終了せず、設定・DB・ルーターには書き込みません。

FirefoxでF5を押して、今あるターミナル（$が表示されている方）に以下を貼り付けます。

~~~bash
echo '=== 作業32 NHK Live起動診断 ==='
grep -iE -A 30 'Traceback|PythonToCppException|ModuleNotFoundError|ImportError|plugin.video.nhklive.*(error|fail)|Error Type:|Error Contents:' "$HOME/.kodi/temp/kodi.log" | tail -100
echo '--- 最新の関連ログ ---'
grep -iE 'nhklive|t1mlib|script.module.requests|script.module.certifi|CCurlFile.*(Failed|Timeout)' "$HOME/.kodi/temp/kodi.log" | tail -35
echo '=== 作業32 完了 ==='
~~~

結果をGoogleフォームへ送ります。ログに認証情報などがある場合は送信前に除いてください。追加インストール、再起動、NHK Liveの再試行はまだ不要です。
