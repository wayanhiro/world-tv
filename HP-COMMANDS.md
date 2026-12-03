# HP COMMAND BOARD

更新：2026-12-03 / 作業35 — 直接配信候補の一括デコード検証

NHK WORLDのKodi実再生に成功しました。DW Englishはdemuxer作成に失敗しました。旧NHK Liveアドオンの再試行は不要です。

作業35は、NHK・DWの既存試聴ファイルと、米国・豪州・英国・カナダ・日本・フィリピン等の公開ニュース・放送局に対応する限定候補を、既存WorldTVの通信ガード付き検証エンジンで一括試験します。公開カタログは候補の発見にのみ使用し、局・配信ホストの対応を限定します。既知の地域制限は回避しません。希望226枠を変更せず、関連する別局は別区分として報告します。最大60候補、1候補ずつ、接続・映像音声の短時間デコードを検証します。候補数は実際のカタログに依存します。

既存PVR・M3U・番組表・世界TVの本番DBには書き込みません。別の試験DBと結果CSVを作成します。NHKの元の試聴ファイル名も確認します。

## 実行

FirefoxでF5。今のターミナル（$が表示される方）で下のコードだけを実行します。長いコードを貼り付ける必要はありません。Kodiは起動したままでOKですが、再生中なら停止すると検証への影響が少なくなります。

~~~bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/c68445f81a85a22e31a4cacf9f4f7d72fe893319/hp-direct-batch35.py' -o /tmp/hp-direct-batch35.py &&
python3 -m py_compile /tmp/hp-direct-batch35.py &&
systemd-inhibit --what=sleep:idle --mode=block --who=WorldTV python3 -u /tmp/hp-direct-batch35.py
~~~

コードは固定コミットから取得します。隔離環境を維持し、家庭内LANや重要アカウントに接続しません。処理中は追加操作不要です。結果は1件ずつCSVに記録します。終了時に成功局名と件数が表示されます。

「作業35 完了」またはエラーが表示されたらGoogleフォームへ送ってください。デコード成功はKodiでの映像・音声の実視聴や権利確認と別です。今回の処理は通常PVRプレイリストへの公開・登録までは行いません。

ソースコード: https://github.com/wayanhiro/world-tv/blob/c68445f81a85a22e31a4cacf9f4f7d72fe893319/hp-direct-batch35.py
