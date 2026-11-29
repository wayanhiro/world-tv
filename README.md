# World TV Project 1.2

見たい放送局を先に選び、その局の配信候補を隔離Linux上で確認します。局・配信・出典と検証履歴はSQLiteに保持します。Python 3.11以上の標準ライブラリを使います。

## ローカルテスト

Windowsでは展開したフォルダーでPowerShellを開き、サンプルデータで実行します。実配信の取得・検証コマンドはLinuxの隔離端末専用です。

```powershell
py -m unittest discover -s tests -v
py -m worldtv --db demo.sqlite3 import-m3u tests/fixtures/channels.m3u --source synthetic
py -m worldtv --db demo.sqlite3 export-csv demo.csv
```

FFmpegとffprobeがPATHにある場合、またはそれぞれの絶対パスを `WORLDTV_TEST_FFMPEG` と `WORLDTV_TEST_FFPROBE` に指定した場合は、ローカルで生成したメディアも検証します。

## 隔離Linuxで実行

```bash
sudo apt update && sudo apt install python3 ffmpeg iproute2 ca-certificates libseccomp2
python3 -m worldtv profile-init --lan <専用LANのIPv4-CIDR>
python3 -m worldtv preflight
```

`<専用LANのIPv4-CIDR>` は専用ネットワークの値に置き換えます。プロファイルには機種、一般ユーザー、専用LANが含まれ、既定は `~/.config/worldtv/hp.json` です。公開物には含めません。既存のSQLiteからの移行は [DEPLOY.md](DEPLOY.md) を参照してください。

接続は専用の有線LANを使います。管理用・家庭内LANの遮断、IPv6転送の遮断、無線・VPNなど別経路の状態は現地で確認します。端末に重要な認証情報を保管しません。 `--confirm-isolation` はこの確認が済んだことを表します。

新しく一覧を用意する場合のコマンドです。既存データベースに候補が存在する場合は連続検証から始められます。

```bash
python3 -m worldtv fetch-source --confirm-isolation
python3 -m worldtv --db "$DB" import-m3u iptv-org.m3u
```

別のM3Uを追加する際は `--source` と `--namespace` を使用します。例の入力はローカルに取得済みのファイルです。iptv-org以外も同じ取り込み口で扱い、出典の種類・運営元・取得日を配信URLごとに関連付けます。

```bash
python3 -m worldtv --db "$DB" import-m3u provider.m3u --source Provider \
  --namespace provider --country-default PH --source-kind official \
  --operator "Provider Name" --acquired-on 2026-11-28
```

`--country-default` は入力の国が単一と確認できる場合に使用します。登録時刻と取得日は別に記録します。入力にない取得日は空欄です。 `--source-kind` は利用者が出典を分類する項目です。配信URLを公式または安全と自動判定する機能ではありません。

## 局を選ぶ

```bash
python3 -m worldtv --db "$DB" classify
python3 -m worldtv --db "$DB" gaps PH
python3 -m worldtv --db "$DB" gaps JP --csv gaps-jp.csv
```

`data/stations.csv` は14か国の初期局マスターです。Sは主要地上波・主要民放・公共放送、Aは主に有名な専門局、Bは地方・系列局や主要ニュース局、Cは優先しないことが具体的に分かる候補、Uは未分類です。ブランド名だけの `data/brands.csv` は調査用です。国とフィードが特定できる局マスター行を用意すると、選局や検証に使えます。出典と資料で確認できた範囲は [DATA-SOURCES.md](DATA-SOURCES.md) を参照してください。

国コードを主キーの一部とし、明示IDまたは局の完全一致名・別名を使います。地域、明示されたフィード、系列、言語、カテゴリと矛盾すると要確認になります。画質表記だけが異なる候補は、同じ局マスター行に集約できます。同じブランドでも異なる地域フィードは、別のマスターIDを割り当てます。放送局を新規追加するには、同じ列のローカルCSVを作って `classify --master local-stations.csv` を実行します。

通常のCSVには `master_id`、優先度、照合方法、根拠、信頼度、要確認を含みます。信頼度は照合方式の目安です。CSVの `channel_id` を使って手動の訂正、優先度調整、お気に入りを登録できます。 `--unlink` は誤ったマスター関連を外す手動判定です。再度自動照合させるには `assign <channel_id> --reset` の後に `classify` を実行します。

```bash
python3 -m worldtv --db "$DB" assign 12 --master-id ph.gma --priority S --evidence "局の同一性を確認"
python3 -m worldtv --db "$DB" favorite 12
```

不足局一覧はマスターを起点に、候補なし、未検証、失敗、L1～L4、代替候補数、地域制限、配信権・契約の確認件数を表示します。地域フィードの照合が未確定の候補は、その局の候補数に含めません。利用中のデータベースを照合して初めて、不足局を実データに基づいて特定できます。

## 連続検証と再開

`DB` は既存SQLiteの絶対パスです。出力フォルダーは版をまたいで使える専用のローカルディレクトリにします。

```bash
systemd-inhibit --what=sleep:idle --mode=block --who=WorldTV --why="TV stream verification" \
  python3 -m worldtv --db "$DB" auto --max-checks 75 --max-minutes 45 --country JP \
  --output-dir "$HOME/.local/share/worldtv/output" --history --confirm-isolation
```

同時検証は1件、バッチは最大50件です。件数・時間の既定は25件・20分、設定可能な最大は1,000件・480分です。未検証のS・Aだけを既定で扱います。Sを先にし、同じ優先度ではURLの多い局を先に消化する前に各局の候補を1件ずつ選びます。日本とフィリピンを優先し、結果を1件ずつ保存します。同じホスト系統またはIPv4へのHTTP要求は1.5秒以上離します。この間隔は同じデータベースへの再開時も引き継がれます。 `--batch-wait` の既定は10秒、 `--error-stop` の既定は連続8件の失敗です。

| 選択対象 | `auto` のオプション |
| --- | --- |
| Bも含める | `--priority S,A,B` |
| 国・地域・系列 | `--country PH --region "Metro Manila" --network "GMA Network"` |
| 地上波またはケーブル | `--kind terrestrial` または `--kind cable` |
| ニュース局 | `--category News` |
| 失敗済みの再検証 | `--failed` |
| 代替URL | `--station ph.gma --alternates` |
| 手動指定 | `--channel 12` または `--station ph.gma` |

選局名の指定は完全一致で、同名異国を絞りたい場合はマスターIDか国コードを併用します。局の明示指定では既定のS・Aフィルターを適用しません。CやUを対象にするには、優先度または局を明示します。既知の契約制限、配信権制限、回避指定を対象から外します。

`Ctrl+C`、シグナル、予期しない終了の後は保存済みキューを再開できます。実行途中で確定しなかった候補は次回に改めて確認します。件数上限は再開後も引き継ぎ、実行時間上限は起動ごとに計り直します。ローカル保存と出力には、配信へ接続する時間枠とは別に後処理時間がかかります。

```bash
systemd-inhibit --what=sleep:idle --mode=block --who=WorldTV \
  python3 -m worldtv --db "$DB" auto --resume --confirm-isolation
```

安全停止の次回再開は連続失敗のカウンターをリセットします。途中のキャンペーンを閉じるには `auto --cancel` を使います。確定した結果は保持します。1.1.0の未終了自動キューは `auto --cancel` で閉じた後、S・Aを対象に新しく開始します。Phase 1の単体キューは `probe --resume --confirm-isolation` で再開できます。単体の明示的な再検証は `probe --retry --stream-id <ID> --limit 1 --confirm-isolation` です。進捗の確認だけなら `status PH` を使用します。

進捗の全体値と失敗内訳は対象国に合う候補の最新結果で集計し、各候補で現在の局とバッチ・連続検証の累計を表示します。残り時間は5件以上の後に5分単位の目安を表示します。

### サスペンド抑止

`systemd-inhibit` は子コマンドを実行している期間だけロックを保持します。実行中と終了後に別のターミナルで `systemd-inhibit --list` を使い、WorldTVの行が実行中に現れて終了後に消えることを確認できます。恒久設定への書き込みはありません。Xfceの実際の30分アイドル経路がロックを尊重するかは、実機で別途確認してください。 [systemd-inhibit](https://www.freedesktop.org/software/systemd/man/latest/systemd-inhibit.html) · [Xfce Power Manager](https://docs.xfce.org/xfce/xfce4-power-manager/start)

## CSV・Kodi用M3U

正常終了または時間上限停止時に日時付きCSVと `current.m3u` を更新します。連続失敗・中断・予期しないエラーでの停止後は、手動で `publish <出力フォルダー> --history` を実行できます。 `--history` はCSVの全検証履歴と日時付きM3Uも保存します。出力名に衝突すると既存ファイルを保護します。

固定名は同一ファイルシステム内で原子的に置換します。任意の既存 `current.m3u` は更新せず、本ツールの管理マーカーを持つファイルだけを更新します。候補が0件のときは過去のファイルを維持します。固定M3Uの権利状態は最終発行時点のものです。権利取り消し後に全候補が対象外になった場合は、古い固定M3UのKodiでの使用を止めてください。

固定名には、S・A・B、7日以内のKodi再生確認、配信権 `confirmed`、契約条件 `public` がそろう配信を使います。Kodiで失敗した候補は、その後に成功を記録するまで通常のM3Uから外します。局またはフィードごとに1候補を選び、代替URLと履歴はSQLiteに保持します。

```bash
python3 -m worldtv --db "$DB" set-rights 42 confirmed --evidence "確認した公式ページと適用範囲"
python3 -m worldtv --db "$DB" review 42 --contract public --safety reviewed --evidence "公開条件の根拠"
python3 -m worldtv --db "$DB" publish "$HOME/.local/share/worldtv/output" --history
```

手動の別ファイルには `export-m3u` を使い、 `--country JP`、`--kind terrestrial`、`--kind cable`、`--priority S,A`、`--category News`、`--favorites` で絞れます。Kodi確認済みは `--min-level 3`、安定視聴は `--min-level 4`、配信権確認済みは `--rights-confirmed-only`、一般公開条件確認済みは `--public-contract-only` です。 `--group-by country` または `category` でKodiのグループ名を選べます。手動出力の既定レベルは試聴候補用のL2です。

Kodiからの再生は隔離した端末で行い、以前のM3Uは保存したまま、利用者がIPTV Simple Clientの参照先を変更します。Kodi自身がURLやHLSを直接取得するため、検証時の通信ガードは適用されません。 [IPTV Simple Client](https://github.com/kodi-pvr/pvr.iptvsimple)

### Kodiの再生確認

| 段階 | 証拠 |
| --- | --- |
| L1 | 入口HTTPの2xx応答を記録 |
| L2 | 短時間の映像・音声デコードに成功。旧版の技術成功もこの段階 |
| L3 | 同一配信候補をKodiで開き、映像が実際に動き音声が聞こえることを確認 |
| L4 | 同じ候補で直近30日内に15分以上の連続視聴を2回、各記録が1時間以上離れて成功。最後のKodi失敗後の記録を使用 |

`trial 42` はL2の配信ID 42だけの `trial-42.m3u` を出力します。利用条件を確認した上で、HPのKodiでこの一局を開きます。映像・音声を両方確認した成功は `kodi 42 played --both`、連続15分を実測できた成功は `kodi 42 played --both --minutes 15`、失敗は `kodi 42 failed --note "確認した症状"` で記録します。

Kodi内部のアドオンからJSON-RPCを使う場合、 `Player.GetActivePlayers` と `Player.GetProperties` の時間・映像・音声トラックを定期取得すると、進行停止・再生終了などの診断ができます。 `OnAVStart` やトラック情報だけでは、画面に映像が表示され音が聞こえたことを確認できません。Phase 1.2のL3・L4は手動観察を使い、外部インターフェースに接続しません。将来の自動化はKodi内のPythonを優先し、家庭内LAN・インターネットへ操作サービスを公開しない構成とします。 [Kodi JSON-RPC](https://kodi.wiki/view/JSON-RPC_API) · [Kodi JSON-RPC スキーマ](https://kodi.wiki/view/JSON-RPC_API/v10)

### KodiとFcitx5

X11上でKodiを終了し、既存のFcitx5を起動したまま、Kodiだけ次のように起動して矢印・Enter・Escを確認します。別アプリでMozcによる入力が続くことも確認します。

```bash
env XMODIFIERS=@im=none kodi
```

この試行はKodiのX11実装がXIMを開くことに基づきます。実機での効果は未確認です。Waylandのネイティブ版には同じ効果を仮定せず、Flatpak版でX11を使う場合は `flatpak run --env=XMODIFIERS=@im=none tv.kodi.Kodi` で個別に試せます。セッション全体のFcitx5設定と自動起動はそのままにします。 [Kodi OmegaのX11入力処理](https://raw.githubusercontent.com/xbmc/xbmc/Omega/xbmc/windowing/X11/WinEventsX11.cpp) · [FcitxのXIM設定](https://fcitx-im.org/wiki/Special%3AMyLanguage/Debug_fcitx5)

`kodi-log` はローカルログ末尾の時刻・関連コンポーネント・HTTPコードを抽出します。引数なしの場合は `~/.kodi/temp/kodi.log`、Flatpakの場合はログのパスを渡してください。 [Kodiのログの場所](https://kodi.wiki/view/Log_file#Log_file_location)

## 検証の境界

- HTTP(S)標準ポート、公開IPv4に限定します。全DNS回答をチェックし、許可された数値IPv4への接続を固定します。TLSは元のホスト名で検証します。HTTPリダイレクトと取得するHLSの子・初期化データ・セグメントにも同じ処理を行います。
- 1候補35秒・本文32 MiB・HTTP要求16回・リダイレクト4回を上限とします。通信本文量と実際の回線上の通信量には差があります。対象形式は鍵なしHLSの一部と直接のMPEG-TS・MP4です。
- FFmpegとffprobeにはローカルパイプだけを渡し、Linuxではソケットなどをseccompで遮断します。CPU・メモリを制限します。OSやネイティブライブラリの完全な隔離を保証するものではありません。
- HTTP 403だけでは地域制限と判定しません。応答から得た分類と、HTTPのステータスなどの構造化情報を維持します。過去のSQLite履歴はそのまま保ち、CSVではURLのパスやクエリ、任意の応答本文・デコーダー診断を出力しません。
