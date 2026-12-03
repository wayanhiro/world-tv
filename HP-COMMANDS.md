# HP COMMAND BOARD

更新：2026-12-03 / 作業45 — 明日のTV接続に向けた統合と残りの希望局探索

作業44は104候補中78件デコード成功、65種類の局・フィード名でした。FUEL TV、Top Gear、BBC Earth、米国主要ネットワーク系列局などが追加されました。配信URLの違い・地域フィード・実際の番組内容は別々に管理します。

作業45では42・43・44の成功結果を実際のURLと局・フィード単位で重複整理し、検索可能なローカル台帳を生成します。さらに未取得の希望局、特定番組FAST、英語・日本語・フィリピン系公開配信候補を最大150件、上限2時間で検証します。既に成功した同じ局・フィードの別URLは原則追加検証しません。45分待機はありません。候補数は実データによります。

FirefoxでF5。以下を一度だけ実行してください。

~~~bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/bc224090435161ad392fcbcb91d714e8ef3bb2a9/hp-ready45.py' -o /tmp/hp-ready45.py &&
python3 -m py_compile /tmp/hp-ready45.py &&
systemd-inhibit --what=sleep:idle --mode=block --who=WorldTV nice -n 12 ionice -c3 python3 -u /tmp/hp-ready45.py
~~~

完了時に末尾の集計をGoogleフォームへ送ってください。寝る場合はそのまま実行して構いません。候補がなくなれば終了します。途中の結果は保存します。

明日使うもの：
- Kodi → Videos → Files → 33 Direct test → 44 Public TV trial：既存の公開放送試聴候補9件。Kodi再生の成功は個別に確認が必要です。
- デスクトップ / World TV / START TV 45.html：技術成功候補の重複整理済み台帳。公式サイト候補への参照リンク付き。
- デスクトップ / World TV / ready45-...：詳細なCSVと追加検証結果。

今回も既存の11,462局、Kodi設定、M3U、EPG、元DBは変更しません。公開索引上のデコード成功と、正当な配信元・日本での利用条件・番組内容の確認は別です。未確認URLを通常のPVRに自動登録しません。今回のHP実行結果は未確認です。
