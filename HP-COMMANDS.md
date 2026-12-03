# HP COMMAND BOARD

更新：2026-12-04 / 作業48 — 今夜最後の保存と明朝の視聴準備

作業47はKodiの再生時計と映像・音声ストリームの機械確認が8/10件成功しました。DW EnglishとFOX WeatherはKodiで再生できませんでした。残りの試聴候補・公式視聴入口も維持します。

今夜の最後の操作で以下を行います。
- 機械確認に成功した8局を既存の動画ソース内の「00 WATCH NOW」にまとめます。個別STRMと独立したM3Uを保存します。
- Kodiのお気に入りを読み取り、原本のコピーと名前一覧をHP内に保存します。未登録局を不要とは判定しません。
- 既存PVRの登録数、グループ、最近の選局履歴を読み取り専用で確認します。履歴は再生成功の証明ではありません。
- 明朝の使い方をデスクトップの「00 WORLD TV 朝の使い方.html」に保存します。
- 既存のお気に入り、PVR、11,462局、M3U、EPG、Kodi設定は変更しません。

FirefoxでF5。以下を一度実行してください。

~~~bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/cb49fc80e85d650ef0ef92233ee043e6e7979e50/hp-final48.py' -o /tmp/hp-final48.py &&
python3 -m py_compile /tmp/hp-final48.py &&
python3 -u /tmp/hp-final48.py
~~~

結果はいつものGoogleフォームに送信しておけば、今夜の作業は終了です。お気に入りの原本はHP内だけに保存し、報告には名前だけを出します。

明朝：
Kodi → Videos → Files → 33 Direct test → 00 WATCH NOW
従来のTVメニューからも選局できます。
公式サービスはデスクトップの WORLD TV 47.html を開きます。ブラウザのお気に入りの保存場所を維持するため、このファイルは上書きしません。

テレビ接続後の映像・音声は実機で確認してください。ケーブル到着前には確認できません。今回の試聴8局も機械確認であり、実際の画面と音声、配信条件の確認は必要です。希望226枠や日本の地上波・BS・CSの確保は未完了です。
