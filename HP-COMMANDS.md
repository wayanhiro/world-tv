# HP COMMAND BOARD

更新：2026-12-03 / 作業43 — 待機なしで新規候補を増やす

作業42は2回目の安定性測定を終え、45分待機中です。今は局の拡充が優先なので、作業42のターミナルでCtrl+Cを押してください。結果は1件ごとに保存済みです。Kodiは閉じません。

作業43は作業42のデータを引き継ぎ、未検証の別フィード、対象国の放送局自身の公開配信候補、公式FASTサービスの公開候補を探索します。既存18候補についても、局名・国・フィードの索引上の身元を記録します。新規候補最大180件を低優先度・同時1件で試験し、3時間を上限とします。候補数は実データ次第です。今回は45分待機や定期再測定を入れず、有用な検証が終われば終了します。

FirefoxでF5。作業42停止後にプロンプトが戻ったら、以下を実行します。

~~~bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/2127c8379cdf44271a101036f48c8f0635b3b4a5/hp-active43.py' -o /tmp/hp-active43.py &&
python3 -m py_compile /tmp/hp-active43.py &&
systemd-inhibit --what=sleep:idle --mode=block --who=WorldTV nice -n 12 ionice -c3 python3 -u /tmp/hp-active43.py
~~~

既存Kodiのチャンネル、M3U、お気に入り、番組表、本番DBは変更しません。認証・地域制限・DRMは回避しません。カタログの名前や配信成功だけでは局の同一性や権利を確認したことにならないので、通常のPVRには自動追加しません。

作業43の終了時はGoogleフォームへ末尾の結果を送ってください。出力先はデスクトップの World TV / active43-... です。既存成功候補の照合表、追加候補一覧、検証結果、試聴用ファイルを保存します。今回のHP実行結果は未確認です。
