# HP COMMAND BOARD

更新：2026-12-04 / 作業49 — 最終仕上げ：Kodi選局ショートカット

作業48でお気に入り21局、既存TV11462局、機械再生確認8局の専用フォルダを確認しました。今回は普段テレビを見るための操作を簡単にします。

Kodiに追加のキーマップを1ファイル作成します。既存のカスタムキーに重複があればそのキーは追加しません。KodiのローカルRPCを利用し、再起動せずキーマップの再読み込みを試みます。視聴していない場合に限り、お気に入り画面が開くことを確認します。既存のお気に入り、PVR、M3U、EPG、画面・音声・ネットワーク設定は変更しません。

FirefoxでF5。以下を一度実行します。

~~~bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/a91f232c0cf64a22689db900b66a9341763095b4/hp-handoff49.py' -o /tmp/hp-handoff49.py &&
python3 -m py_compile /tmp/hp-handoff49.py &&
python3 -u /tmp/hp-handoff49.py
~~~

Kodiに戻ったら操作します。

- Ctrl+F6：現在のお気に入り一覧（今後の追加も反映）
- Ctrl+F7：既存TVチャンネル一覧
- Ctrl+F8：00 WATCH NOW（機械再生確認8局）

上記は今回追加するキーです。実際にキーが反映されたかは実機で確認してください。反映できなくても従来のメニューは使えます。Kodiをわざわざ再起動しないでください。

デスクトップに WORLD TV 操作メモ.txt を作成します。ローカルRPCで読み取れる場合は現在のお気に入り名もHP内に保存します。お気に入り原本のコピーは外部へ送信しません。

結果をGoogleフォームへ送れば今夜の作業は終了です。朝はテレビ接続後に映像・音声を確認し、Kodiを使って選局します。希望局の追加確保、テレビ上での実視聴、リモコン対応は後日の改善です。

参考：https://kodi.wiki/view/Keymap
https://kodi.wiki/view/Window_IDs
