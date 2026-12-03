# HP COMMAND BOARD

更新：2026-12-04 / 作業50 — 本来の目的：外部配信の差分探索と補完

今回は既存局の確認ではありません。元の世界TVデータベースを基準にし、Kodiの実際のローカルM3U・キャッシュも見つかれば読み取り専用で照合します。実際のM3Uが見つからない場合は元DBとの比較に限定されることを明記します。

以下の7索引をそれぞれ全体取得し、既存URLを除外します。

- Free-TV/IPTV 全体M3U
- Cold Open の出版社別公開配信集
- Public IPTV の公開配信集
- Broadcast Atlas の公式配信集
- Nexonic の公開配信集
- Doubo の公式配信集
- iptv-org 最新全体M3U

索引同士は重複・派生関係があるため、7つの独立した放送元を意味しません。取得失敗は記録して次に進みます。

外部差分は「同一局IDの代替URL」「同名局の可能性があるURL」「元リストに名前が見つからないURL」に分類します。局名のみで同一局・完全な新規局と断定しません。以前の113技術成功URLについても、元リスト内外の内訳を初めて計算します。

新規URLのみを対象に、希望226枠・お気に入り・番組別FAST・サーフ・車・日本・英語圏・フィリピンを優先。公開配信の根拠を持つ候補を最大350件、全体上限5時間でガード付きのデコード検証します。候補件数は実データによります。45分待機や成功済みURLの繰り返し検証はありません。

## 今夜最後の操作

FirefoxでF5。次の3行をまとめて一度実行してください。

~~~bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/633fc338fbde051787b102b4412bf4c12a1551f1/hp-external50.py' -o /tmp/hp-external50.py &&
python3 -m py_compile /tmp/hp-external50.py &&
systemd-inhibit --what=sleep:idle --mode=block --who=WorldTV nice -n 12 ionice -c3 python3 -u /tmp/hp-external50.py
~~~

HPは電源を入れたままで構いません。途中で追加操作は不要です。終了時には「作業50 完了」が出ます。通信・検証が早く終わればその時点で終了します。既存Kodiの設定・お気に入り・PVR・M3U・EPGは変更しません。通常のTV視聴への自動統合はまだ行いません。

結果は World TV / external50-... に保存します。

- Source coverage.csv：索引ごとの取得数・新規URL数
- Prior successful delta.csv：過去成功URLの元リスト外の内訳
- External URL delta private.csv：新規・代替候補、出所、除外理由、URL（HP内のみ）
- Results.csv：今回の新規URL検証結果（候補がある場合）
- Supplement trial.csv：配信元の根拠がある技術成功候補

Kodiで試す場合は Videos → Files → 33 Direct test → 50 External supplement。第一者ドメイン一致または出版社別の公開配信根拠を持つ成功候補のみ個別STRMと独立M3Uにします。索引の説明だけで配信権・地域・放送内容を最終確認したことにはなりません。認証・DRM・地域制限・広告条件は回避しません。元リスト外の判定は実際に読み取れた比較範囲に限ります。

朝に末尾の集計をGoogleフォームへ送ってください。URL一覧は外部送信不要です。

今回の処理は新規ソース差分が目的で、既存11462局の再検証ではありません。HPでの今回の実行結果はまだ未確認です。
