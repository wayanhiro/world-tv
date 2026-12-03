# HP COMMAND BOARD

更新：2026-12-03 / 作業44 — 希望局優先の探索とテレビ接続準備

作業43は30件中17件の技術成功でしたが、希望外の局が多く、同名の別国局も混ざりました。今回は国コードと局名を照合し、米国主要ネットワーク、英語圏主要局、日本・フィリピンの希望局、番組別FAST、サーフ・車・ドキュメンタリー系を優先します。公開配信候補を最大200件、同時1件、低優先度、上限3時間で試験します。候補数はデータ次第です。待機による時間稼ぎはしません。

既存のKodiで登録した「33 Direct test」フォルダの中に「44 Public TV trial」を新設し、既存の公開放送の技術成功候補をまとめます。既存の11,462局やお気に入り、PVR設定、M3U、EPGは変更しません。新規の技術成功候補は別の試験フォルダに保存し、利用条件・実際の番組内容・地域フィードが未確認のものを通常のPVRへ追加しません。

FirefoxでF5、ターミナルで以下を実行してください。

~~~bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/4abcb4d4717ad18abed4a2c1cb51035d1c57e3de/hp-focus44.py' -o /tmp/hp-focus44.py &&
python3 -m py_compile /tmp/hp-focus44.py &&
systemd-inhibit --what=sleep:idle --mode=block --who=WorldTV nice -n 12 ionice -c3 python3 -u /tmp/hp-focus44.py
~~~

Kodiを閉じる必要はありません。試聴する場合は Videos → Files → 33 Direct test → 44 Public TV trial を開いてください。再生できない場合は無理に繰り返さなくて構いません。実際の候補数・Kodi再生可否はまだ未確認です。

完了後、末尾の集計をGoogleフォームに送ってください。保存先はデスクトップ World TV / focus44-... です。
