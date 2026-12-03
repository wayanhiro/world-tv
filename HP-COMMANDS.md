# HP COMMAND BOARD

更新：2026-12-03 / 作業25 — アドオン管理画面を直接開く

KodiのVideo add-ons一覧から戻れないため、ローカルのKodi操作コマンドでアドオン管理画面を直接開きます。Kodiは終了しません。設定・ファイアウォールは変更しません。

FirefoxでF5を押し、診断用ターミナル（$が出ている方）で実行。

~~~bash
if command -v kodi-send >/dev/null; then
    kodi-send --host=127.0.0.1 --action='ActivateWindow(AddonBrowser,addons://)'
else
    echo 'kodi-send が見つかりません。'
fi
~~~

Alt+TabでKodiに戻り、Install from zip file を選択します。ローカル操作機能が無効の場合は画面が変わらない可能性があります。その場合は設定を勝手に変更せず、Kodiホームに戻って左側のAdd-onsにカーソルを合わせ、右側のEnter add-on browserまたは左上の箱アイコンから管理画面を開きます。

## ZIPの導入順

Home folder → Downloads → Kodi-NHK-official

1. script.module.certifi-2023.5.7.zip
2. script.module.chardet-5.1.0.zip
3. script.module.idna-3.10.0.zip
4. script.module.urllib3-2.2.3.zip
5. script.module.requests-2.31.0.zip
6. script.module.t1mlib-4.0.9.zip
7. plugin.video.nhklive-4.0.11.zip

Unknown sourcesの有効化が必要な場合、公式配布ミラーから取得したこの7個だけをインストールし、終了後に元の状態へ戻します。既存IPTV設定は維持します。

NHK Liveを開き、映像・音声を確認します。

参考 https://kodi.wiki/view/Opening_Windows_and_Dialogs
