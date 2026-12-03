# HP COMMAND BOARD

更新：2026-12-03 / 作業24 — 取得済みNHK Liveをインストールし再生

作業23は7個のZIP取得に成功しています。ダウンロードし直す必要はありません。Kodiの内部DBを直接書き換えず、Kodiの標準インストール機能を使用します。既存PVR・M3U・番組表は維持します。

## 1. Kodiのインストール画面へ

Alt+TabでKodiに戻る。ホーム画面左上の歯車（Settings）→ Add-ons → Install from zip file。

Unknown sourcesが無効という表示が出たら Settings を選び、Unknown sources を一時的に有効化して確認ダイアログで Yes。元の状態を覚えておきます。外部リポジトリは追加しません。

## 2. ZIPを依存順に導入

Install from zip file → Home folder → Downloads → Kodi-NHK-official。

下記の順で各ZIPを選び、インストール完了通知を確認してから次へ進みます。各ファイルでInstall from zip fileを開き直します。

1. script.module.certifi-2023.5.7.zip
2. script.module.chardet-5.1.0.zip
3. script.module.idna-3.10.0.zip
4. script.module.urllib3-2.2.3.zip
5. script.module.requests-2.31.0.zip
6. script.module.t1mlib-4.0.9.zip
7. plugin.video.nhklive-4.0.11.zip

エラーが出た場合は続けず、下の診断コマンドを実行します。既に導入済みのものを無理に上書きする必要はありません。

## 3. 再生する

ホーム → Add-ons → Video add-ons → NHK Live → 開く。ライブの項目が出たら選択して、映像・音声を確認します。再生は未確認です。

Unknown sourcesを今回有効にした場合は、Settings → System → Add-ons → Unknown sources を無効に戻します。Kodiは終了しません。

## 4. 結果報告

映像と音声が出たか報告してください。エラーや再生不可ならFirefoxに切り替え、作業23の診断用ターミナル（$が表示される方）で下記を実行し、Googleフォームに送ります。Kodi起動用ターミナルには触りません。

~~~bash
echo '=== 作業24 Kodi導入結果 ==='
grep -iE 'CAddonInstallJob|nhklive|t1mlib|script.module.certifi|script.module.requests|error <general>' "$HOME/.kodi/temp/kodi.log" | tail -60
echo '=== 作業24 完了 ==='
~~~

ログ内の認証情報などは送信前に除いてください。

参考: https://kodi.wiki/view/Add-on_manager

この作業はNHK Liveの導入と再生試験です。226局のPVRザッピングが完成するわけではありません。
