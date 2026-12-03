# HP COMMAND BOARD

更新：2026-12-03 / 作業40 — Kodi視聴中の低負荷一括デコード検証

作業39の手動選局ガイドは任意です。手作業で226局を確認する必要はありません。Kodiでテレビを見ている間に、HP側で固定226枠の既存代替候補を再選定し、まだデコード検証していない公開配信候補を自動検証します。

HEAD応答が成功した候補だけに絞りません。公開カタログとの一致、放送局自身の配信先、一般の配信基盤を利用する無料放送・ニュース・FAST候補などを対象にします。配信元の確認が必要な有料放送の再送信、認証・DRM・地域制限、特殊ヘッダーや疑わしい中継は対象外です。配信基盤やカタログとの一致だけで権利を確認済みとは判定しません。

最大180候補・180分、同時デコード1件、優先度を低くして4秒ずつ間隔を空けます。既に試験済みのURLは除き、同一枠で成功した場合は残り候補の試験を省きます。連続失敗等で停止します。実際の候補数は選定結果次第です。

## 実行

FirefoxでF5を押し、いつものターミナルで以下を実行します。今回はKodiを閉じる必要も再生を止める必要もありません。

~~~bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/2a04be8a24e0d7c82c8a137be7f2236806f92c5b/hp-watch-batch40.py' -o /tmp/hp-watch-batch40.py &&
python3 -m py_compile /tmp/hp-watch-batch40.py &&
systemd-inhibit --what=sleep:idle --mode=block --who=WorldTV nice -n 12 ionice -c3 python3 -u /tmp/hp-watch-batch40.py
~~~

そのままKodiで通常どおり視聴して構いません。もし映像が途切れるなど視聴に影響がある場合は、作業40を実行しているターミナルだけでCtrl+C。Kodiには触りません。完了済みの結果はCSVに残ります。低優先度でも回線競合等は完全には防げません。

既存PVR、M3U、お気に入り、番組表、本番SQLiteは変更しません。別の試験DBを使用し、成功結果は候補リストとして記録します。未確認の候補を通常の視聴リストへ追加しません。

終了したらGoogleフォームへ末尾の集計を送ってください。選定・除外理由と試験結果を別々に保存します。配信元の確認とKodiでの実視聴は次の段階です。

ソース: https://github.com/wayanhiro/world-tv/blob/2a04be8a24e0d7c82c8a137be7f2236806f92c5b/hp-watch-batch40.py
