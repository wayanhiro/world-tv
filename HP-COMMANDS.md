# HP COMMAND BOARD

更新：2026-12-03 / 作業38 — 既存Kodi登録局とお気に入りの活用

作業37では技術成功局が9局になりました。今後は単純な局数ではなく、海外の主要地上波・ケーブル・希望FAST、日本の地デジ・BS・CSなど、実際に見たい放送を優先します。

既存KodiのTVデータベースを読み取り専用で調べ、全登録局名・グループ・お気に入り・希望226枠との名前照合をまとめます。Kodiの設定、チャンネル、M3U、番組表、世界TV DBには変更を加えません。名前一致は候補であって、同じ国・地域フィード、再生可否、配信権の確定ではありません。現在のお気に入りも維持します。

FirefoxでF5。現在のターミナルで以下を実行します。

~~~bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/7ec35c08c3c34e93225dfec615e7edeba59a5521/hp-kodi-inventory38.py' -o /tmp/hp-kodi-inventory38.py &&
python3 -m py_compile /tmp/hp-kodi-inventory38.py &&
python3 -u /tmp/hp-kodi-inventory38.py
~~~

結果をGoogleフォームへ送信してください。配信URLや認証情報は報告に含めません。

出力先の selection38-... フォルダに以下を作成します。

- Channel finder.html: Firefoxで局名を検索できるローカル選局一覧。希望枠やお気に入り名との一致に絞り込めます。
- Kodi channels.csv: 全TV登録局
- Kodi favorites.csv: お気に入り名と種類
- 226 Kodi name matches.csv: 希望枠ごとの候補数・名前

Kodi内で視聴条件を確認できる局を実際に試聴し、気に入った局はコンテキストメニューの Add to favourites で登録します。お気に入り登録後にこの作業を再実行すれば新しい一覧を作れます。お気に入りの名前が同じだけでは配信URLの一意な特定にはならないので、後で照合します。

今回は通信による再生検証ではなく、既存環境の選局を効率化します。手動確認済みと技術検証済みは区別します。

参照 https://kodi.wiki/view/Databases/TV
https://kodi.wiki/view/Favourites.xml
