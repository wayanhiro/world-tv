# HP COMMAND BOARD

更新：2026-12-03 / 作業46 — 明日のテレビ接続準備

作業45で成功URL113件、索引上の局・フィード96種類に統合できました。同じ索引から追加探索しても0件だったので、今回は重複検証を繰り返さず、テレビから使う入口を整えます。

・既存9局の試聴ファイルを新しい選局フォルダにまとめます。
・成功113URLを対象に、放送局自身の公式ドメインと一致する公開配信候補を抽出します。追加件数はデータによります。
・日本、米国、カナダ、英国・豪州・フィリピン、サーフィン・自動車等の公式視聴入口28件をテレビ向けの大きな表示でまとめます。
・現在の画面・音声出力を読み取り専用で確認します。

FirefoxでF5。ターミナルで以下を1回実行してください。

~~~bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/d7474f08eb3cdf9301e4bd1e2960d356d414b5cb/hp-tv-start46.py' -o /tmp/hp-tv-start46.py &&
python3 -m py_compile /tmp/hp-tv-start46.py &&
python3 -u /tmp/hp-tv-start46.py
~~~

明日の操作:
- Kodi: Videos → Files → 33 Direct test → 46 TV START
- Firefox: デスクトップの WORLD TV START.html を開く
- 既存のTVメニューもそのまま使えます。

公式入口は日本からの視聴を保証するものではありません。FUEL TV+は有料サービスの条件があり、Top Gearは公式視聴案内へのリンクです。米国系列局の公式ニュースと地上波全番組は別です。技術成功だけで利用条件や局の同一性を確定しません。既存PVR、M3U、番組表、お気に入り、画面設定、音声設定は変更しません。HDMI接続後の解像度や音声は実機確認が必要です。

終了時の集計をGoogleフォームへ送ってください。今回は待機や繰り返し試験はありません。
