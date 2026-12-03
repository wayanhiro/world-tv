# HP COMMAND BOARD

更新：2026-12-03 / 作業37 — 別索引の追加検証とテレビ視聴用メニュー

作業36では6局の技術成功を確認しました。固定226枠は保持します。今回は同じ索引の単純な再試験ではなく、Free-TVの別索引と現行の局・フィードIDを使い、主要ニュース・公開放送の候補を追加検証します。無関係な局、認証・地域制限の回避、第三者の有料放送再送信は対象外です。

あわせて、既存成功局の試聴ファイルと28の放送局・公式サービスの入口を新しい視聴フォルダにまとめます。公式サイトへのリンクは直接配信や日本からの視聴成功を意味しません。

FirefoxでF5。現在のターミナルで以下を実行します。Kodiを閉じる必要はありません。再生中なら停止しておきます。

~~~bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/dce71766b9950f859ae0e75a3853a06625cc0856/hp-tv-ready37.py' -o /tmp/hp-tv-ready37.py &&
python3 -m py_compile /tmp/hp-tv-ready37.py &&
systemd-inhibit --what=sleep:idle --mode=block --who=WorldTV python3 -u /tmp/hp-tv-ready37.py
~~~

処理中の追加操作は不要です。候補数は実際の索引に依存します。最大100候補・120分ですが、取得できた候補が少なければ早く終わります。結果は逐次保存。既存PVR、M3U、番組表、世界TV本番DBは変更しません。

完了後、末尾の集計をGoogleフォームへ送ってください。デスクトップの World TV / START TV 37.html をFirefoxで開くと公式視聴ページ一覧を使えます。新しい ready37-... / Kodi trial には技術成功のSTRMとM3Uが入ります。利用条件確認後、KodiのVideos / Filesで開けます。NHK以外のKodiでの実再生はまだ確認していません。

ソース:
https://github.com/wayanhiro/world-tv/blob/dce71766b9950f859ae0e75a3853a06625cc0856/hp-tv-ready37.py
https://github.com/Free-TV/IPTV
https://channel.rakuten.co.jp/
https://www.plex.tv/ja/live-tv-channels/
