# HP COMMAND BOARD

更新：2026-12-03 / 作業39 — 見たい局から選ぶ

作業38で既存TV登録数11462件、お気に入り0件を確認しました。ただし226/226という集計は空の項目も数えていたため誤りです。今回は既存の局名と以前の照合候補の別名を使い、実際に候補がある枠だけ数えます。

FirefoxでF5、現在のターミナルで以下を実行してください。選局ガイドを自動でFirefoxに開きます。

~~~bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/ce0e07f54ba1463a1d7363d37d2ee9a9c9d1fb5c/hp-priority39.py' -o /tmp/hp-priority39.py &&
python3 -m py_compile /tmp/hp-priority39.py &&
python3 -u /tmp/hp-priority39.py &&
firefox --new-tab "$(cat "$HOME/.local/share/worldtv/ops/selection38-latest.txt")/Priority 39.html" >/dev/null 2>&1 &
~~~

## 実際の選局

選局ガイドで局名とグループを確認し、KodiのTV → Channelsへ移動。左矢印でサイドメニューを開き、Filterがあれば局名で絞り込みます。視聴条件が確認できる局を選び、映像・音声が出ることを確認します。

気に入った局の一覧項目を選んでCキー（または右クリック）→ Add to favourites。お気に入り機能が利用できない項目は無理に操作しません。Kodiは終了不要です。

1万局全部を今夜見る必要はありません。まず見たい局を数件選んで実際にお気に入り登録を試してください。後でお気に入りをまとめて抽出します。

選局ガイドはローカルの名前照合のみです。同じ地域フィード・配信権・再生可否は確定しません。既存のKodi設定、M3U、世界TV DBは変更しません。

末尾の集計をGoogleフォームに送ってください。エラーの場合も同様です。
参考 https://kodi.wiki/view/Favourites
https://kodi.wiki/view/Basic_controls
