# HP COMMAND BOARD

更新：2026-12-03 / 作業36 — 固定226枠の一括探索・デコード・試聴リスト作成

作業35の成功5局を引き継ぎ、固定226枠すべてについて最新の公開局・フィード・配信索引と照合します。局の公式サイトと配信先の一致、既知の局別CDN、または日本・世界向けと明示されたFAST配信先を候補にします。一般公開の候補探索であり、索引だけでは権利や日本からの視聴可否は確定しません。既知の制限、認証、DRM、地域制限、特殊ヘッダーは回避しません。

全226枠の候補数と除外理由を記録し、最大180候補（各枠最大4候補、前回成功分を含む）のうち新規候補を順にガード付きデコード検証します。前回成功分は同じURLを再試験しません。上限は180分、連続失敗などによる安全停止あり。実際に試験する候補数は公開索引と照合結果で決まります。226局や180候補の再生成功を保証するものではありません。

既存PVR・M3U・番組表・世界TV本番DBは変更しません。成功したものから別フォルダに試聴用STRMとM3Uを作ります。通常のPVRリストとは別です。

## 実行

FirefoxでF5、今使っているターミナル（$ が表示される方）で以下だけ実行します。Kodiで再生中なら停止します。Kodiの終了・PCの再起動は不要です。

~~~bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/8d8f094781eb717c38048b3365eecb76c0a05656/hp-direct-batch36.py' -o /tmp/hp-direct-batch36.py &&
python3 -m py_compile /tmp/hp-direct-batch36.py &&
systemd-inhibit --what=sleep:idle --mode=block --who=WorldTV python3 -u /tmp/hp-direct-batch36.py
~~~

実行中はPCから離れて構いません。結果は逐次CSVに保存します。終了後は画面末尾の集計をGoogleフォームへ送ってください。エラーでも同様です。

出力:
- 226 discovery.csv: 固定リスト全枠の最新候補数・除外理由
- results.csv: 各試験結果
- Kodi trial/: 成功候補の試聴用STRMとTechnical trial.m3u
- trial.sqlite3: 今回だけの試験DB

デコード成功と実際のKodi再生は別扱いです。NHK以外のKodi再生確認は未完了です。試聴ファイルは利用条件確認後に使います。

ソースコード: https://github.com/wayanhiro/world-tv/blob/8d8f094781eb717c38048b3365eecb76c0a05656/hp-direct-batch36.py
公開索引仕様: https://github.com/iptv-org/api
