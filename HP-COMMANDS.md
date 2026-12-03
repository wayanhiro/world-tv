# HP COMMAND BOARD

更新：2026-12-03 / 作業34 — 直接再生ファイルの実視聴

作業33でNHK WORLD-JAPANとDW EnglishのHLS取得に成功しました。まだ映像・音声の再生は確認していません。既存PVR、M3U、番組表、Kodi設定は変更しません。

FirefoxでF5を押し、現在のターミナル（$が表示される方）で以下を実行します。Kodiは終了しません。

~~~bash
thunar "$HOME/Desktop/World TV/33 Direct test" >/dev/null 2>&1 &
~~~

ファイルマネージャーが開きます。Kodiがウィンドウモードで起動しているので、NHK WORLD-JAPAN.strm をKodiのウィンドウ内にドラッグして再生できるか試してください。ドラッグが機能しない場合は繰り返さず、下記のKodi標準操作に進みます。

## Kodi標準操作（ドラッグが効かない場合）

Kodiホーム → Videos → Files → Add videos → Browse → Home folder → Desktop → World TV → 33 Direct test → OK → OK。

コンテンツの種類はNone。ライブラリへのスキャンは不要です。一度フォルダを登録したらNHK WORLD-JAPAN.strmとDW English.strmを個別に選んで再生できます。旧TV/PVRとは別の試聴用フォルダです。

NHKが再生できたら停止してDW Englishを再生します。映像と音声が出た局名を報告してください。エラーの場合はKodiを終了せず、次の診断コードを現在のターミナルで実行してGoogleフォームへ送ります。

~~~bash
echo '=== 作業34 再生ログ ==='
grep -iE 'VideoPlayer|OpenFile|InputStream|CDVD|CCurlFile.*(Failed|Timeout)|error <general>' "$HOME/.kodi/temp/kodi.log" | tail -45
echo '=== 作業34 完了 ==='
~~~

ログに秘密情報があれば送信前に除いてください。映像再生確認が済むまでPVRのプレイリストを変更しません。公式視聴ページは同じフォルダのOfficial TV.htmlから開けます。
