# 作業85 — WORLD TVリモコン常設版を正式導入

利用者が作業84で短押し・長押しとも成功と報告。作業83の強制終了も成功済み。操作仕様は確定。5分制限を廃止し、Bluetooth切断・再接続時にリモコンを取り直す常設プロセスに変更する。Xfceログイン時にリモコンと修復版Kodiを自動起動（既存の競合する自動起動があればKodiの追加起動はしない）。Kodiは隔離ネットワークの経路を確認してから起動。リモコンとKodiは別プロセス・別systemdユニットにして、Kodiの強制終了と起動を従来通り個別に操作する。リモコンの接続が切れてもKodiを勝手に再起動しない。

三本線短押し＝C（コンテキストメニュー）、1秒長押し＝独立システムメニュー。その他ボタンは作業84の仕様を維持。既存のキーマップ、お気に入り、PVR、Bluetooth認証、ネットワーク、ルーター、OSの自動ログイン設定は変更しない。前回のチャンネル自動再生・Bluetoothによるスリープ復帰は別途確認する。

**前の試験を終えてから実行。Kodiは起動したままでOK。LANはまだ抜かない。** リモコンの中央を押す指示が出たら短押し。sudoパスワードはローカルで入力。今回の常設版は初めての導入なので、動作するまではキーボードを外さない。

```bash
(
set -euo pipefail
D="$(mktemp -d)"
trap 'rm -rf "$D"' EXIT
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/f6a68dbed8ce17bcaebb4816ffad9faee2ffd0df/v2/install-permanent.sh' -o "$D/install-permanent.sh"
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/849aa9f2e7bdc8c172cb42852277364c5ec78e1a/v2/remote-permanent.py' -o "$D/remote-permanent.py"
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/9e57916c12e220a4eb16a55e1bb94121e5513433/v2/worldtv-v2.py' -o "$D/worldtv-v2.py"
bash -n "$D/install-permanent.sh"
python3 -m py_compile "$D/remote-permanent.py" "$D/worldtv-v2.py"
bash "$D/install-permanent.sh"
)
```

導入後はターミナルを閉じても動く。5分制限なし。通常視聴、三本線短押しと長押しが引き続き機能するか確認し、出力と結果をフォームへ。リモコンの接続許可はローカルで実際の機器固有IDを確認し、その1台だけudevで現ユーザーに読み取り権限を与える。全キーボードへの権限付与や常時root実行は行わない。固有IDを確認できない場合は安全停止。サービスがactiveでもREMOTE READYの実測が必要。

再起動は今回は不要。安定動作を確認した後、次回のPC起動で自動ログインの有無、修復版Kodiの自動起動、リモコン再接続を検証する。自動ログイン未設定の場合はログイン画面を通る必要がある。Wi-Fiへの移行は既存隔離APを安全に用意した後の別工程。

## 常設版の停止・復元

リモコン機能だけ停止：

```bash
systemctl --user stop worldtv-remote-v2.service
```

再開：

```bash
"$HOME/.local/lib/worldtv-v2/session-start.sh" install
```

自動起動の停止は `~/.config/autostart/worldtv-remote-v2.desktop` を無効化または削除。完全に権限設定を戻す場合はサービス停止後に、今回追加した `/etc/udev/rules.d/99-worldtv-remote-v2.rules` だけを削除して `sudo udevadm control --reload-rules` を実行し、リモコンを再接続する。既存のキーマップ、Kodi、Bluetoothペアリングを削除しないこと。

---

# 作業84 — 三本線の短押しで右クリック、長押しでシステムメニュー

作業83で利用者からKodi強制終了成功の報告。強制終了と起動を分離したシステムメニュー、既存の上下左右・Enter・Esc、その他のボタン割り当ては維持する。三本線の短押しはKodiでCキー（選択項目のコンテキストメニュー）を送信し、1秒長押しはLinux側の独立システムメニューを開く。長押し後に離しても短押しは発生させない。Kodi以外に短押しでCキーを送らない。長押し判定はリモコンが押下と解放を正しく通知することが前提であり、今回実測する。

前の試験を終えてから実行。Kodiは開いたままでよい。キーマップ、Bluetooth、パッケージ、ネットワークは変更しない。前回までの試験コードが動いていた場合はCtrl+Cで止める。今回は5分の操作試験。

```bash
(
set -euo pipefail
D="$HOME/.local/state/worldtv-v2/trial79"
test -f "$D/worldtv-v2.py"
test -f "$D/trial-config.json"
if pgrep -f '[w]orldtv-remote[0-9]+\..*/capture.py' >/dev/null; then
  echo '前のリモコン試験を終了してから実行してください'; exit 1
fi
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/21aac522435872f8210d6b44623114d2446d4d25/v2/remote-bridge.py' -o "$D/remote-bridge.py.new"
python3 -m py_compile "$D/remote-bridge.py.new"
mv "$D/remote-bridge.py.new" "$D/remote-bridge.py"
sudo -v
R="$(sudo mktemp -d /run/worldtv-remote84.XXXXXXXX)"
trap 'sudo -n rm -f -- "$R/capture.py"; sudo -n rmdir -- "$R"' EXIT
sudo install -m 700 -o root -g root "$D/remote-bridge.py" "$R/capture.py"
echo '=== 作業84 / short and long menu press ==='
sudo timeout 340s python3 -I "$R/capture.py" capture | python3 "$D/remote-bridge.py" gui
echo '=== 作業84 終了 ==='
)
```

WAKE表示で中央短押し、REMOTE READY表示後に操作。Kodiのテレビ局一覧で1局選択して三本線を短押し、お気に入りへ追加できることを確認。次に三本線を1〜2秒長押ししてシステムメニューが表示されることを確認。戻るでメニューを閉じる。強制終了の再試験は不要。結果をフォームへ。MENU_SHORT / MENU_LONG のログで判定する。成功後に常時運用とWi-Fi移行へ進む。実機での長押し動作はまだ未確認。

---

# 作業83 — Kodi強制終了と起動を分離したリモコンメニュー

作業82で利用者からリモコン操作・独立メニュー成功の報告。再起動だけはフリーズのため失敗とのこと。作業82のフォームログはまだ未着。原因は断定せず、再起動を「Kodiを強制終了」「Kodiを起動」の別項目に変更。強制終了は確認画面を挟み、現在のユーザーのkodi.binだけにSIGKILLを送り、残存確認を行う。自動再起動しない。通常終了できる時はそちらを優先。強制終了は未保存設定・DB書き込みが失われる可能性あり。PCや他アプリは終了しない。

前の5分試験が終了してターミナルに戻ってから実行。Kodiが固まったままでも実行可能。Bluetooth・キーマップ・パッケージは変更しない。LANは接続したまま。

```bash
(
set -euo pipefail
D="$HOME/.local/state/worldtv-v2/trial79"
test -f "$D/remote-bridge.py"
test -f "$D/trial-config.json"
if pgrep -f '[w]orldtv-remote82\..*/capture.py' >/dev/null; then
  echo '前の試験をCtrl+Cで終了してから実行してください'; exit 1
fi
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/7183e8280f7e1bdd1d553c2fd3ae8a3be35e4b44/v2/worldtv-v2.py' -o "$D/worldtv-v2.py.new"
python3 -m py_compile "$D/worldtv-v2.py.new"
mv "$D/worldtv-v2.py.new" "$D/worldtv-v2.py"
python3 -m py_compile "$D/remote-bridge.py"
sudo -v
R="$(sudo mktemp -d /run/worldtv-remote83.XXXXXXXX)"
trap 'sudo -n rm -f -- "$R/capture.py"; sudo -n rmdir -- "$R"' EXIT
sudo install -m 700 -o root -g root "$D/remote-bridge.py" "$R/capture.py"
echo '=== 作業83 / remote trial ==='
sudo timeout 340s python3 -I "$R/capture.py" capture | python3 "$D/remote-bridge.py" gui
echo '=== 作業83 終了 ==='
)
```

WAKE表示で中央を短押し、REMOTE READY表示後に三本線を押す。「Kodiを強制終了」を選択して確認画面で実行。Kodiが消えたらホーム短押しで起動、または三本線→Kodiを起動。5分間の試験。強制終了の結果や起動エラーをフォームへ送信。電源OFF/PC再起動/スリープは今回は試さなくてよい。新規設定追加なし。常時運用は次段階。

---

# 作業82 — リモコン検出条件を修正して操作試験を再開

作業81（11:44:00）：zz-worldtv-remote81.xml作成成功、既存設定競合なし。専用入力取得だけが Exact Bluetooth remote not found; no grab で停止。BluetoothのPnP情報とLinux入力デバイスのvendor/productは必ずしも同じではない。今回は名称とBluetoothバスで対象を限定し、30秒間スリープ復帰を待つ。名称が一致した機器の実際のIDも記録する。複数のリモコンを識別できない場合は安全停止。通常キーボードは取得しない。

作業81の設定、導入済みパッケージはそのまま使用する。再ペアリング、設定追加、Kodi終了・再起動は不要。LANは接続したまま。コード実行後、WAKEと出たらリモコンの中央を短押し。REMOTE READYと出たらホームを短押ししてKodiを起動し、基本操作と三本線メニューを確認する。すでにKodiが動いている場合はそのまま操作試験を開始する。

```bash
(
set -euo pipefail
D="$HOME/.local/state/worldtv-v2/trial79"
test -f "$D/trial-config.json"
test -f "$D/worldtv-v2.py"
H="$(cat "$HOME/.local/state/worldtv/play61-profile.txt")"
test -f "$H/.kodi/userdata/keymaps/zz-worldtv-remote81.xml"
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/b8112ec2118007b307bf7a94c5c6b6b0d523db0c/v2/remote-bridge.py' -o "$D/remote-bridge.py"
python3 -m py_compile "$D/remote-bridge.py"
sudo -v
R="$(sudo mktemp -d /run/worldtv-remote82.XXXXXXXX)"
trap 'sudo -n rm -f -- "$R/capture.py"; sudo -n rmdir -- "$R"' EXIT
sudo install -m 700 -o root -g root "$D/remote-bridge.py" "$R/capture.py"
echo '=== 作業82 / remote trial ==='
sudo timeout 340s python3 -I "$R/capture.py" capture | python3 "$D/remote-bridge.py" gui
echo '=== 作業82 終了 ==='
)
```

5分間の操作試験。上下左右は通常の矢印、中央Enter、戻るEsc。三本線の独立メニューを優先して試す。電源操作はまだ選ばない。ターミナルでCtrl+Cすると中断可能。結果をフォームへ。今回も実機での専用操作は未確認。リモコンが検出されない場合は再ペアリングせず、入力ノードの名称/バス等を追加で確認する。

---

# 作業81 — キーボードと同じ基本操作＋独立システムメニュー

作業80は未実施のためスキップ。ユーザー希望により、上下左右は矢印、中央はEnter、戻るはEscをそのまま送信する。Kodiの従来のキーマップや画面別ナビゲーションは一切変更しない。EscとBackspaceの使い分けは実際の既存設定と操作感を確認して決定する。ホームはお気に入り（Kodi未起動時は修復版起動）、三本線は独立メニュー、巻き戻しは前局、再生停止は消音、早送りは番組表。追加キーマップは特殊ボタン4個だけ。音量・選局は既存Kodi操作を優先し、上下左右を強制変更しない。

作業79で依存パッケージ導入済み。再インストール、再ペアリング、旧作業80は不要。Kodiを終了した状態で実行。LANは接続したまま。5分間の試験。通常キーボードの矢印/Enter/Escは変更しない。独立メニューはKodiとは別プロセスで動くが、Linux/X11が応答していることが前提。

```bash
(
set -euo pipefail
if pgrep -u "$(id -u)" -x kodi.bin >/dev/null; then echo 'Kodiを終了してから実行'; exit 1; fi
D="$HOME/.local/state/worldtv-v2/trial79"
mkdir -p "$D"
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/28cdbdb51b29511e45c07ae7cc397e0e9c6e7981/v2/remote-bridge.py' -o "$D/remote-bridge.py"
python3 -m py_compile "$D/remote-bridge.py" "$D/worldtv-v2.py"
python3 "$D/remote-bridge.py" setup 192.168.78.0/24
sudo -v
R="$(sudo mktemp -d /run/worldtv-remote81.XXXXXXXX)"
trap 'sudo -n rm -f -- "$R/capture.py"; sudo -n rmdir -- "$R"' EXIT
sudo install -m 700 -o root -g root "$D/remote-bridge.py" "$R/capture.py"
echo '=== 作業81 / remote trial ==='
sudo timeout 310s python3 -I "$R/capture.py" capture | python3 "$D/remote-bridge.py" gui
echo '=== 作業81 終了 ==='
)
```

REMOTE READYが出たらホーム短押しで起動。まず矢印・中央・戻るでいつものKodi操作ができるか確認。次に三本線で独立メニュー、上下・中央・戻るを試す。ホーム・巻き戻し・再生停止・早送りは余裕があれば確認。電源OFF/PC再起動/スリープはまだ選ばない。5分で標準リモコン操作へ戻る。途中停止はターミナルでCtrl+C。結果をフォームへ。追加XMLはzz-worldtv-remote81.xmlのみ。元の設定に戻す場合はKodi終了後にこのファイルだけを削除。既存のナビゲーション設定は読み取りのみ。特殊キーやメニューの実動作は未検証。

---

# 作業80 — 既存キーボード設定を残したリモコン操作試験

作業79（11:37:32）：python3-evdev、xdotool導入成功。既存worldtv-navigation49.xmlにFキー割り当てがあったため、キーマップ作成前に安全停止。再インストール、再ペアリングは不要。今回はCtrl+Shift+Fキーの組み合わせに変更し、通常のFキーと既存設定を保持する。Kodiの公式キーマップでサポートされる修飾キーを使う。既存の組み合わせと競合する場合も安全停止する。

Kodiを終了した状態で実行（すでに終了済みならそのまま）。LANは抜かない。5分間だけリモコンを専用操作に切り替える。取得用プロセスは管理者所有の一時ディレクトリ内で動かし、GUI/Kodiは通常ユーザーで動かす。電源操作や自動起動はまだ試さない。

```bash
(
set -euo pipefail
if pgrep -u "$(id -u)" -x kodi.bin >/dev/null; then echo 'Kodiを終了してから実行'; exit 1; fi
D="$HOME/.local/state/worldtv-v2/trial79"
mkdir -p "$D"
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/90829bc2e1c4ac426dd4116653219926f45029c7/v2/remote-bridge.py' -o "$D/remote-bridge.py"
python3 -m py_compile "$D/remote-bridge.py" "$D/worldtv-v2.py"
python3 "$D/remote-bridge.py" setup 192.168.78.0/24
sudo -v
R="$(sudo mktemp -d /run/worldtv-remote80.XXXXXXXX)"
trap 'sudo -n rm -f -- "$R/capture.py"; sudo -n rmdir -- "$R"' EXIT
sudo install -m 700 -o root -g root "$D/remote-bridge.py" "$R/capture.py"
echo '=== 作業80 / remote trial ==='
sudo timeout 310s python3 -I "$R/capture.py" capture | python3 "$D/remote-bridge.py" gui
echo '=== 作業80 終了 ==='
)
```

REMOTE READYが出たらホーム短押しで修復版Kodiを起動する。選局・音量・中央・戻る・ホーム・巻き戻し・消音・番組表を確認。三本線で独立メニューを開き、上下・決定・戻るを試す。必要に応じKodi再起動を試す。5分で標準リモコン操作に戻る。途中で止めるならターミナルでCtrl+C。結果をフォームに送信。電源OFF、PC再起動、スリープは今回は選ばない。Kodiで動かないボタンがあれば具体的に記録。追加XMLはzz-worldtv-remote80.xmlのみ。元の設定に戻すならKodiを閉じてそのファイルだけを削除する。旧キーマップには触れない。

---

# 作業79 — リモコン専用操作と独立メニューの5分間試験

作業78（11:28:38）：全11ボタンのEV_KEYを2回取得。103/108/105/106/96/158/172/139/168/164/208。ホームはKEY_HOMEPAGEでFirefoxが開いた。Bluetooth再ペアリング不要。X11の標準ショートカットと競合するため、対象リモコンだけを一時的に取得し、Kodiや独立メニューに専用操作を送る方式にする。PCの通常キーボードは取得しない。

**最初にKodiを通常終了。LANは接続したまま。** 以下を一度実行する。追加パッケージpython3-evdevとxdotool、修復版の専用キーマップ1個だけを追加する。自動起動やルーター設定は変更しない。5分でリモコンの標準操作に戻る。途中で終了するならターミナルを選んでCtrl+C。パスワードはフォームへ送らない。

```bash
(
set -eu
if pgrep -u "$(id -u)" -x kodi.bin >/dev/null; then echo 'Kodiを通常終了してから実行'; exit 1; fi
sudo apt-get install -y --no-install-recommends python3-evdev xdotool
D="$HOME/.local/state/worldtv-v2/trial79"
mkdir -p "$D"
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/c15e32ad9abed2ab8182efe08c8845e2b5a87277/v2/remote-bridge.py' -o "$D/remote-bridge.py"
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/2ffacc285591f44cf7bf929b6ac652c7b5844f45/v2/worldtv-v2.py' -o "$D/worldtv-v2.py"
python3 -m py_compile "$D/remote-bridge.py" "$D/worldtv-v2.py"
python3 "$D/remote-bridge.py" setup 192.168.78.0/24
sudo -v
echo '=== 作業79 / remote trial ==='
sudo timeout 310s python3 -I "$D/remote-bridge.py" capture | python3 "$D/remote-bridge.py" gui
echo '=== 作業79 終了 ==='
)
```

REMOTE READY が表示されたらホームを短押しして修復版Kodiを起動（または既存の修復版アイコンを使う）。視聴中に上下（選局）、左右（音量）、中央（局一覧）、戻る、ホーム（お気に入り）、巻き戻し（前局）、再生（消音）、早送り（番組表）を試す。三本線で独立メニューが開くか確認。上下と中央で選択、戻るで閉じる。今回は電源OFF・PC再起動・スリープを実行せず、メニュー表示とKodi再起動だけ必要に応じて試す。5分で終了するので、結果をフォームへ。Kodi画面ごとのキー動作、独立メニューの最前面表示は試作であり未検証。入力デバイスのvendor/productが想定と違えば安全停止するため、その場合は報告。

元の設定へ戻す必要がある場合はKodiを終了してから、修復版のuserdata/keymaps/zz-worldtv-remote79.xmlだけを削除する。ほかの設定やデータベースは変更しない。通常キーボードはF1〜F11の一部に追加割り当てがある間だけKodiで影響を受けるが、通常の矢印・Enterは変更しない。

---

# 作業78 — 接続成功！ Fire TVリモコン全ボタンの信号を取得

作業77（2026-12-07 11:25:06）：Paired/Bonded/Trusted/Connected 全てyes、WakeAllowed yes、入力ノードevent16登録。BlueZのセキュリティ変更なし。作業74〜77の再実行・再ペアリング不要。event番号は変わるので自動検出する。今回はKodiやXfce設定を変更せず、実際のキー入力を取得する。

次のコードを実行。sudoパスワードが必要なら入力してから、xevの小ウィンドウをマウスでクリックしてフォーカスを当てる。

押す順番：上、下、左、右、中央、戻る、ホーム、三本線、巻き戻し、再生/停止、早送り。各ボタンを短く1回、2秒程度間隔を空けて押す。最後にホームと三本線をそれぞれ2秒長押し。今回はホームの10秒長押しは不要。ウィンドウが閉じるまで（最大55秒）PCのキーボードや他のBluetooth機器は操作しない。X11が一部キーを横取りしてもカーネル側で取得する。

```bash
(
set -eu
sudo -v
D="$(mktemp -d)"
trap 'rm -rf "$D"' EXIT
python3 - <<'PY' > "$D/devices"
from pathlib import Path
import re
for p in Path("/sys/class/input").glob("event*"):
    try:
        name=(p/"device/name").read_text().strip()
        if re.search(r"amazon|fire.?tv",name,re.I):
            print("/dev/input/"+p.name)
    except OSError: pass
PY
if [ ! -s "$D/devices" ]; then
  echo 'リモコン入力デバイスなし。リモコンの中央を押して復帰させてから再試行'
  exit 1
fi
echo '=== 作業78 / remote input ==='
while IFS= read -r p; do
  sudo timeout 55s stdbuf -oL evtest "$p" >"$D/$(basename "$p").log" 2>&1 &
done < "$D/devices"
echo 'xevのウィンドウをクリックして、指定順にボタンを押してください（55秒）'
timeout 55s stdbuf -oL xev -event keyboard >"$D/xev.log" 2>&1 || true
wait || true
echo '=== Linux kernel EV_KEY ==='
while IFS= read -r p; do
  echo "$(basename "$p")"
  grep -E '^Event:.*type 1 \(EV_KEY\)' "$D/$(basename "$p").log" || true
done < "$D/devices"
echo '=== X11 keys ==='
awk '/^Key(Press|Release) event/ {kind=$1} /keycode [0-9]+ \(keysym/ {print kind, $0}' "$D/xev.log"
echo '=== 作業78 完了 ==='
)
```

結果をGoogleフォームへ。順番を間違えた場合はその旨を記載する。X11とカーネルの両方を見てキー割り当てを決める。WakeAllowedは実際のスリープ復帰成功を保証しないため、後で試験する。Wi-Fi移行は別工程。

---

# 作業77 — リモコン再検出とペアリング再開（削除なし）

作業76では旧登録の削除は成功したが、18秒間の再検索で発見できず停止。2回目の貼り付けも途中でCtrl+C中断。Kodi等への変更なし。今回は先にGUIでリモコンを発見してから処理する。作業74〜76は再実行不要。

1. 元のFire TV Stickの電源を抜いた状態で、MintのBluetoothマネージャーを開き「検索」をクリック。リモコンをHPの近くに置き、ホームを10〜20秒長押し。最大60秒ほど検索する。必要なら新品の電池を試す。
2. Amazon Fire TV Remoteが表示されたら、まだGUIでペアリングせず、以下を実行。再検出できなければその旨を報告する。既存登録を削除する操作は含まない。

```bash
python3 - <<'PY'
import subprocess as s,re,time
def bt(*args,limit=10):
    try:
        p=s.run(["bluetoothctl",*args],capture_output=True,text=True,timeout=limit)
        return p.returncode,re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]","",p.stdout+p.stderr)
    except s.TimeoutExpired: return 124,"Timeout"
def safe(t):
    return re.sub(r"(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}","[MAC]",t)
def status(mac):
    return dict(re.findall(r"^\s*(Paired|Bonded|Trusted|Connected|Blocked):\s*(yes|no)",bt("info",mac)[1],re.M))
print("=== 作業77 ===",flush=True)
devices=[]
for line in bt("devices")[1].splitlines():
    m=re.match(r"Device ([0-9A-Fa-f:]{17}) (.*)",line)
    if m and m[2].strip()=="Amazon Fire TV Remote": devices.append(m[1])
print("Remote candidates:",len(devices),flush=True)
if len(devices)!=1: raise SystemExit("対象を再検出してから実行。変更なし")
mac=devices[0]
st=status(mac)
print("Before:",st,flush=True)
if st.get("Blocked")=="yes": raise SystemExit("Blocked; no change")
if st.get("Paired")=="no":
    print("ホームを10秒長押し。再ペアリング開始",flush=True)
    rc,t=bt("--agent","NoInputNoOutput","--timeout","45","pair",mac,limit=50)
    print("Pair:",rc,safe(t),flush=True)
time.sleep(2)
st=status(mac)
print("After:",st,flush=True)
if st.get("Bonded")=="yes":
    if st.get("Trusted")!="yes":
        rc,t=bt("trust",mac)
        print("Trust:",rc,safe(t),flush=True)
    if st.get("Connected")!="yes":
        rc,t=bt("connect",mac,limit=20)
        print("Connect:",rc,safe(t),flush=True)
else:
    print("Bonded not confirmed; no security bypass.")
print("Final:",status(mac),flush=True)
from pathlib import Path
for d in Path("/sys/class/input").glob("event*"):
    try:
        if re.search(r"amazon|fire.?tv", (d/"device/name").read_text(),re.I):
            print("Remote input node:",d.name)
    except OSError: pass
print("=== 作業77 完了 ===")
PY
```

結果をフォームに送信。入力が反応する場合はその旨も記載。再検出失敗時は登録削除やBlueZ設定変更を繰り返さず、型番を確認してリモコン固有のリセット手順を検討する。

---

# 作業76 — Fire TVリモコンの認証情報を作り直す

作業75実測：BlueZ 5.72、Paired yes、Bonded no、Trusted no、Connected yes、HID UUIDあり、入力ノード0。bluetoothdが Rejected connection from !bonded device を記録。まず通常の認証付き再ペアリングを1回だけ試す。対象は検出済みのAmazon Fire TV Remoteのみ。他の機器、BlueZセキュリティ、Kodi、Wi-Fi、ルーターは変更しない。

元Fire TV Stickの電源を抜き、Bluetoothマネージャーを閉じる。リモコンの電池を30秒外して戻す。下記を実行。途中「ホームを10秒長押し」と出たらすぐ実施する。旧ペアリングを対象リモコンだけ解除して、PIN入力のない機器用の標準BlueZエージェントで再ペアリングする。認証情報の保存を確認できた場合だけ信頼設定する。

```bash
python3 - <<'PY'
import subprocess as s,re,time
def bt(*args,limit=10,agent=False):
    cmd=["bluetoothctl"]+(["--agent","NoInputNoOutput","--timeout","25"] if agent else [])+list(args)
    try:
        p=s.run(cmd,capture_output=True,text=True,timeout=limit)
        t=re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]","",p.stdout+p.stderr)
        return p.returncode,t
    except s.TimeoutExpired:
        return 124,"Timeout"
def safe(t):
    return re.sub(r"(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}","[MAC]",t)
def status(mac):
    t=bt("info",mac)[1]
    return dict(re.findall(r"^\s*(Paired|Bonded|Trusted|Connected|Blocked):\s*(yes|no)",t,re.M))
print("=== 作業76 / re-pair ===",flush=True)
devices=[]
for line in bt("devices")[1].splitlines():
    m=re.match(r"Device ([0-9A-Fa-f:]{17}) (.*)",line)
    if m and m[2].strip()=="Amazon Fire TV Remote": devices.append(m[1])
if len(devices)!=1: raise SystemExit("対象1台を特定できないため変更なし")
mac=devices[0]
print("Before:",status(mac),flush=True)
if status(mac).get("Bonded")!="yes":
    rc,t=bt("remove",mac)
    print("Remove:",rc,safe(t),flush=True)
    if rc or "Device has been removed" not in t: raise SystemExit("旧登録解除を確認できないため停止")
    print("今すぐリモコンのホームを10秒長押ししてください",flush=True)
    rc,t=bt("--timeout","18","scan","on",limit=23)
    if mac.lower() not in bt("devices")[1].lower():
        raise SystemExit("再検出できず停止。ホーム長押しを確認")
    print("Re-pairing...",flush=True)
    rc,t=bt("pair",mac,agent=True,limit=32)
    print("Pair:",rc,safe(t),flush=True)
time.sleep(2)
st=status(mac)
print("After pairing:",st,flush=True)
if st.get("Bonded")=="yes":
    rc,t=bt("trust",mac)
    print("Trust:",rc,safe(t),flush=True)
    if status(mac).get("Connected")!="yes":
        rc,t=bt("connect",mac,limit=18)
        print("Connect:",rc,safe(t),flush=True)
else:
    print("Bonded not confirmed; no security bypass.",flush=True)
print("Final:",status(mac),flush=True)
from pathlib import Path
for d in Path("/sys/class/input").glob("event*"):
    try:
        n=(d/"device/name").read_text().strip()
        if re.search(r"amazon|fire.?tv",n,re.I): print("Remote input node:",d.name)
    except OSError: pass
print("=== 作業76 完了 ===")
PY
```

結果をフォームへ。ボタンでFirefoxがスクロールするかも確認する。Bonded yesかつ入力ノードができれば次のボタン割り当てへ進む。再度Bonded noなら古いリモコン固有の互換性を検討する。認証なしHIDを全機器に許可するClassicBondedOnly=falseやBlueZダウングレードは今回実施しない。

---

# 作業75 — Fire TVリモコン接続とLinux入力の切り分け

作業74 Aは成功。Wi-Fi/Bluetooth有効、xbindkeys/evtest/tkinter導入済み。Cは入力0件。BluetoothマネージャーではAmazon Fire TV Remoteが検出されているが、ボタン反応なし。既存作業の再実行不要。今回は対象リモコンの接続状態、HIDデバイス登録、カーネル入力を直接調べる。BlueZ設定、Kodi、Wi-Fi、ルーターは変更しない。

元Fire TV Stickが通電していれば電源を外す。リモコンをHPの近くに置く。下記を実行したら、指示が表示されている25秒間に上下・中央・戻る・三本線などを何度か押す。sudoを求められたらローカル入力。Bluetoothアドレスは出力しない。

```bash
(
set -eu
echo '=== 作業75 / Bluetooth HID ==='
bluetoothctl --version
python3 - <<'PY'
import subprocess as s,re
def bt(*args):
    try: return s.run(["bluetoothctl",*args],text=True,capture_output=True,timeout=8).stdout
    except s.TimeoutExpired: return ""
devices=[]
for line in bt("devices").splitlines():
    m=re.match(r"Device ([0-9A-Fa-f:]{17}) (.*)",line)
    if m and re.search(r"Amazon.*(?:Fire|Remote)|Fire TV Remote",m[2],re.I): devices.append(m[1])
print("Remote candidates:",len(devices))
for i,mac in enumerate(devices,1):
    print("Remote",i)
    for line in bt("info",mac).splitlines():
        if re.search(r"^\s*(Paired|Bonded|Trusted|Connected|Blocked|ServicesResolved|Icon|Class|UUID):",line):
            print(line.strip())
PY
echo '=== Bluetooth HID modules ==='
lsmod | grep -E '^(hidp|uhid|hid_generic|bluetooth)\b' || true
echo '=== Kernel input capture: press remote buttons now (25 sec) ==='
sudo python3 - <<'PY'
import time,select,struct,os,re
from pathlib import Path
event=struct.Struct("@llHHi")
fds={}
seen=set()
end=time.monotonic()+25
try:
    while time.monotonic()<end:
        for d in Path("/sys/class/input").glob("event*"):
            try:
                name=(d/"device/name").read_text().strip()
                bus=(d/"device/id/bustype").read_text().strip()
                if not (bus=="0005" or re.search(r"amazon|fire.?tv",name,re.I)): continue
                if d.name in seen: continue
                fd=os.open("/dev/input/"+d.name,os.O_RDONLY|os.O_NONBLOCK)
                fds[fd]=d.name
                seen.add(d.name)
                print("Bluetooth input:",d.name,"Fire TV name match:",bool(re.search(r"amazon|fire.?tv",name,re.I)),flush=True)
            except OSError: pass
        if not fds: time.sleep(.5); continue
        ready,_,_=select.select(list(fds),[],[],.5)
        for fd in ready:
            try: data=os.read(fd,event.size*64)
            except OSError:
                os.close(fd); del fds[fd]; continue
            for _,_,typ,code,value in event.iter_unpack(data):
                if typ==1: print(fds[fd],"EV_KEY",code,value,flush=True)
finally:
    for fd in fds: os.close(fd)
print("Bluetooth input nodes observed:",len(seen))
PY
echo '=== Bluetooth journal / filtered ==='
sudo journalctl -u bluetooth -b -n 120 --no-pager -q 2>/dev/null | grep -Ei 'hid|input|auth|bond|pair|connect|reject|fail|error' | sed -E 's/([[:xdigit:]]{2}:){5}[[:xdigit:]]{2}/[MAC]/g; s/([[:xdigit:]]{2}_){5}[[:xdigit:]]{2}/[MAC]/g' | tail -n 25 || true
echo '=== 作業75 完了 ==='
)
```

結果をGoogleフォームへ。Paired/ConnectedとEV_KEYの有無を照合して次の処置を決める。セキュリティ設定緩和やBlueZのダウングレードは現時点では行わない。

---

# 作業74 — 無線機能の有効化とFire TVリモコンのペアリング・入力取得

2026-12-07 / 作業73の実測：Intel Wireless 7265、Wi-Fi PHY 1、Bluetooth controller 1、両方soft block=1 / hard block=0。X11、Kodi 20.5、既存修復版ランチャーあり。Python構文チェック成功。追加ハード購入はまだ不要。実際の無線通信はこれから試験する。

## A. 初期準備（LAN接続のまま）

次のコードを一度実行。無線の有効化と不足パッケージ3個の導入のみ。Kodi・OpenWrt・既存プロファイル・自動起動は変更しない。Wi-Fi保存済み接続が存在する場合は家庭側への誤接続を防ぐためWi-Fiを有効にしない。sudoのパスワードはローカルで入力し、フォームに送らない。

```bash
(
set -eu
echo '=== 作業74 A ==='
sudo rfkill unblock bluetooth
bluetoothctl power on
P="$(nmcli -t -f TYPE connection show)"
N="$(printf '%s\n' "$P" | grep -Ec '^(wifi|802-11-wireless)$' || true)"
echo "Saved Wi-Fi profiles: $N"
if [ "$N" -eq 0 ]; then
  sudo rfkill unblock wifi
  nmcli radio wifi on
else
  echo 'Existing Wi-Fi profiles; leave Wi-Fi unchanged until isolated AP is ready.'
fi
sudo apt-get install -y --no-install-recommends xbindkeys python3-tk evtest
echo '=== radio status ==='
rfkill list
bluetoothctl show | grep -E 'Powered:|Pairable:' || true
nmcli -t -f TYPE,STATE device status
command -v xbindkeys evtest
python3 -c 'import tkinter; print("tkinter OK")'
echo '=== 作業74 A 完了 ==='
)
```

パッケージ取得エラーが出た場合はエラーを報告し、無理に別リポジトリを追加しない。Wi-Fi接続先はまだ設定しない。LANを抜かない。

## B. リモコンの接続

1. 元のFire TV Stickが近くで通電している場合は電源を外す。リモコンに電池を入れる。
2. MintのメニューからBluetooth Manager（Bluetoothマネージャー）を開く。検索を開始し、リモコンのホームボタンを約10秒長押し。
3. Amazonのリモコンと確認できるデバイスを選び、ペアリング・接続。必要なら信頼設定。別の機器を無理に削除しない。見つからない場合はその結果を報告する。

## C. ボタン入力を取得（ペアリングできた場合）

以下を実行すると小さなxevウィンドウが開く。そのウィンドウにマウスでフォーカスを当て、リモコンを次の順で各1回押す：上、下、左、右、中央、戻る、ホーム、三本線、巻き戻し、再生/停止、早送り。各押下は1秒以上空ける。最後にホームと三本線を各2秒程度長押し。PCのキーボードでは入力しない。終わったらマウスでxevウィンドウを閉じるか75秒で自動終了する。

```bash
(
echo '=== 作業74 C / remote keys ==='
timeout 75s stdbuf -oL xev -event keyboard | awk '/^Key(Press|Release) event/ {kind=$1} /keycode [0-9]+ \(keysym/ {print kind, $0; fflush()}'
echo '=== 作業74 C 完了 ==='
)
```

A・Cの結果とBの接続可否をGoogleフォームへ送信する。キーが一部出ない場合もそのままでよい。X11 keycodeはKodi内部のkey IDとは異なるので、未測定のキー割り当てを断定しない。Wi-Fi隔離APの設定とV2本体導入は次段階。スリープ復帰は未確認。

---

# 作業73 — WORLD TV V2：無線LAN・Bluetooth・リモコン対応の準備

2026-12-07 / LANケーブルとキーボードを撤去して、Fire TVリモコンだけで日常視聴できる構成にする。既存の修復版Kodi、PVR、局データ、お気に入り、隔離ネットワークは維持する。

まず下記をHPで一度実行。無線機能と必要ソフトの有無を読み取るだけ。Kodi終了不要。Wi-Fi、Bluetooth、ルーター、Kodi設定は変更しない。パスワードやMAC、SSIDは出力しない。LANケーブルはまだ抜かない。

```bash
(
set -eu
D="$(mktemp -d)"
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/2ffacc285591f44cf7bf929b6ac652c7b5844f45/v2/worldtv-v2.py' -o "$D/worldtv-v2.py"
python3 -m py_compile "$D/worldtv-v2.py"
python3 "$D/worldtv-v2.py" probe
)
```

結果をいつものGoogleフォームへ送信。次の段階でBluetoothペアリングとボタン信号取得、隔離Wi-Fi作成、システムメニューの試験を行う。実機結果を確認するまではインストール・自動起動の変更を行わない。

V2ソース・設計・移行手順：
- [worldtv-v2.py](v2/worldtv-v2.py)
- [wifi-migration.sh](v2/wifi-migration.sh)
- [README.md](v2/README.md)

実装試作には、Kodiの画面別キーマップ生成、Linux側の独立メニュー、Kodi単体復旧、電源操作の確認、隔離ルート待ち自動起動、前回チャンネル復元用の任意アドオンを含む。入力コードと無線設定は未確定。Bluetooth復帰、全画面時のグローバルキー動作、アドオン互換性は実機試験必須。REGZAの電源連携は今回の必須条件から外す。

---

# 作業72 — 日本・日本語の登録局を全件抽出

作業71と同じ修復版TVデータベースを読み取り専用で検索。Kodiを終了する必要なし。ネット・設定・お気に入り・DB・M3Uは変更しない。日本の放送局、海外の日本語番組、グループ名にJapan/日本を含む局を抽出する。URLは出力しない。


```bash
python3 - <<'PY'
from pathlib import Path
import sqlite3,re
l=Path.home()/".local/state/worldtv"
h=Path((l/"play61-profile.txt").read_text().strip())
dbs=sorted((h/".kodi/userdata/Database").glob("TV*.db"),key=lambda p:int(re.search(r"(\d+)$",p.stem).group(1)) if re.search(r"(\d+)$",p.stem) else -1,reverse=True)
if not dbs: raise SystemExit("TVデータベースなし")
c=sqlite3.connect(dbs[0].as_uri()+"?mode=ro",uri=True,timeout=2)
c.execute("PRAGMA query_only=ON")
def cols(t): return {r[1] for r in c.execute("PRAGMA table_info("+t+")")}
cc=cols("channels")
if "sChannelName" not in cc: raise SystemExit("局名列なし")
where=" WHERE bIsRadio=0" if "bIsRadio" in cc else ""
rows=c.execute("SELECT sChannelName FROM channels"+where).fetchall()
pat=r"japan|jpn|japanese|nippon|nihon|nhk|nittere|nittele|fuji.?tv|tokyo|tv.?asahi|tvasahi|(^|\W)(tbs|jnn|ann|nnn|jctv|jtv|bs11|bs12|bs4k|j:com|wowow|abema|qvc)(\W|$)|japanet|shop.?channel|weather.?news|fuji.?next|fuji.?one|fuji.?two|放送|日本|日テレ|テレビ|テレ東|フジ|朝日|総合|日経|アニメ|ジャパ"
print("TV登録:",len(rows))
print("=== 局名検索 ===")
for n in sorted({str(x[0]) for x in rows if x[0] and re.search(pat,str(x[0]),re.I)},key=str.casefold): print(n)
g=cols("channelgroups");m=cols("map_channelgroups_channels")
if {"idGroup","sName"}<=g and {"idGroup","idChannel"}<=m and "idChannel" in cc:
    print("\n=== 日本グループ ===")
    for gid,name in c.execute("SELECT idGroup,sName FROM channelgroups"):
        if re.search(r"japan|jpn|japanese|日本|(^|\W)jp(\W|$)",str(name),re.I):
            print("グループ:",name)
            for (n,) in c.execute("SELECT DISTINCT ch.sChannelName FROM channels ch JOIN map_channelgroups_channels m ON ch.idChannel=m.idChannel WHERE m.idGroup=? ORDER BY ch.sChannelName",(gid,)): print(n)
print("=== 作業72 完了 ===")
PY
```

結果をGoogleフォームへ。局名やグループによる候補抽出であり、放送言語や実際の再生成功は別に判定する。

---

# 作業71 — F1放送局・全登録局の名前を直接検索

Kodiの検索で候補が見つからないため、修復版のTVデータベースを読み取り専用で検索する。Kodiを終了する必要なし。ネット接続・Kodi設定・お気に入り・M3U・DBを変更しない。外部URLは出力しない。F1放送権や現在の再生可否はこの検索では判定しない。


```bash
python3 - <<'PY'
from pathlib import Path
import sqlite3,re
l=Path.home()/".local/state/worldtv"
h=Path((l/"play61-profile.txt").read_text().strip())
dbs=sorted((h/".kodi/userdata/Database").glob("TV*.db"),key=lambda p:int(re.search(r"(\d+)$",p.stem).group(1)) if re.search(r"(\d+)$",p.stem) else -1,reverse=True)
if not dbs: raise SystemExit("TVデータベースなし")
c=sqlite3.connect(dbs[0].as_uri()+"?mode=ro",uri=True,timeout=2)
c.execute("PRAGMA query_only=ON")
cols={r[1] for r in c.execute("PRAGMA table_info(channels)")}
if "sChannelName" not in cols: raise SystemExit("チャンネル名の列が見つかりません")
where=" WHERE bIsRadio=0" if "bIsRadio" in cols else ""
rows=c.execute("SELECT sChannelName"+(", bIsHidden" if "bIsHidden" in cols else ", 0")+" FROM channels"+where).fetchall()
print("DB:",dbs[0].name,"TV登録:",len(rows))
groups=[
("英語系",r"sky.{0,12}sport|fox.{0,12}sport|fox.{0,4}506|super.?sport|be.?in|tsn|espn|f1 channel|formula.?1"),
("無料放送候補",r"(^|\W)orf\W*1|m4.?sport|tipik|srf.?info|rtl|rtbf|servus"),
("その他スポーツ",r"dazn|canal.?\+|eleven.?sport|spor.?tv|diema.?sport|fuji.?tv|フジテレビ|v.?sport|tv3\+"),
("インドネシア",r"(^|\W)(gtv|inews|rcti|mnctv|trans.?7|trans.?tv|tvri)(\W|$)")]
for label,pat in groups:
    found=sorted({str(n)+(" [非表示]" if hidden else "") for n,hidden in rows if n and re.search(pat,str(n),re.I)},key=str.casefold)
    print("\n==",label,len(found),"==")
    for n in found: print(n)
print("\n=== 作業71 完了 ===")
PY
```

結果をGoogleフォームに送信。放送局名だけを出力する。検索で見つからないことと、実際に未登録であることを区別する。

---

# 作業70 — 起動直後のフリーズを生きた状態で診断

2026-12-06：Linux再起動直後のKodiで選局不良・フリーズ再発。作業61では再生と正常終了成功、63では起動ロック修正済み。今回は起動時のPVR/EPG読み込み、描画、ディスク負荷を区別する。チャンネルや設定の変更、Kodi終了、再起動はしない。作業64・69を繰り返さない。

Kodiが固まっている状態のままAlt+TabでFirefox/ターミナルへ戻り、次のコードを実行。Kodiを先に緊急終了しない。デスクトップに戻れない場合は無理をしない。


```bash
(
L="$HOME/.local/state/worldtv"
H="$(cat "$L/play61-profile.txt")"
echo '=== 作業70 起動時の状態 ==='
date -Is
uptime
free -m
vmstat 1 4
for p in $(pgrep -u "$(id -u)" -x kodi.bin); do
  ps -p "$p" -o pid,stat,etime,pcpu,pmem,rss
  ps -L -p "$p" -o tid,stat,wchan:30,comm | head -n 65
done
python3 - "$H/.kodi/temp/kodi.log" "$HOME/.kodi/temp/kodi.log" <<'PY'
import re,sys
from pathlib import Path
from collections import Counter
terms=("PVR","EPG","IPTV","channel","database","texture","image","curl","timeout","VAAPI","GLX","XRANDR","CVideoPlayer","error","fatal")
for p in map(Path,sys.argv[1:]):
    if not p.is_file(): continue
    a=p.read_text(errors="replace").splitlines()
    print("profile:", "repair" if "play61." in str(p) else "original", "lines:",len(a))
    print("last 300:",dict(Counter(k for s in a[-300:] for k in terms if k.lower() in s.lower())))
    for s in a[-35:]:
        stamp=re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d(?:\.\d+)?",s)
        print(stamp.group() if stamp else "-",",".join(k for k in terms if k.lower() in s.lower()))
PY
echo '=== カーネルのGPU/ディスクエラー（件数のみ） ==='
journalctl -k -b --no-pager -q 2>/dev/null | grep -Eic 'GPU HANG|i915.*(hang|reset|wedged)|I/O error|Out of memory' || true
echo '=== 作業70 完了（設定変更なし） ==='
)
```

Googleフォームに結果を送る。固まった瞬間が「起動直後のホーム」「テレビ一覧を開いた直後」「選局時」「再生中」のどれだったかも添える。診断後は必要なら緊急終了。通常起動で視聴する場合はチャンネル/番組表の読み込みが落ち着くまでメニューを操作せず、回復するかを見る。診断時点でKodiプロセスがない場合はフリーズ中の状態は取得できていないため、その旨を区別する。ログ原文、URL、認証情報は出力しない。

---

# 作業69 — 元のロゴを確実に復元

作業68は安全チェックで停止、変更なし。作業67の再実行でローカル画像に変更済みのXMLもバックアップされたため、最新バックアップだけを選ぶのは不適切だった。今回は外部画像のある過去バックアップを全件調べ、現在の局名・再生アクションと一致する項目だけ画像を復元する。登録局・順序・再生先は変更しない。画面設定は読み取りのみ。

Kodiを終了して以下を一度実行。


```bash
(
set -eu
umask 077
L="$HOME/.local/state/worldtv"
H="$(cat "$L/play61-profile.txt")"
case "$H" in "$L"/play61.*/home) ;; *) echo '想定外のプロファイル'; exit 1;; esac
if pgrep -u "$(id -u)" -x kodi.bin >/dev/null; then echo 'Kodiを先に終了'; exit 1; fi
python3 - "$L" "$H/.kodi/userdata" <<'PY'
from pathlib import Path
import sys,os,shutil,tempfile,xml.etree.ElementTree as ET
l,u=map(Path,sys.argv[1:])
p=u/"favourites.xml"
r=ET.parse(p)
a=r.getroot().findall("favourite")
key=lambda x:(x.get("name"),x.text)
before=[key(x) for x in a]
sources=sorted(l.glob("fav67.*/favourites.before.xml"),key=lambda f:f.stat().st_mtime)
art={}
for f in sources:
    items=ET.parse(f).getroot().findall("favourite")
    for x in items:
        t=x.get("thumb","")
        if "http" in t.lower(): art.setdefault(key(x),set()).add(t)
    print("候補バックアップ:",f.parent.name,"外部画像:",sum("http" in x.get("thumb","").lower() for x in items))
changed=0
for x in a:
    choices=art.get(key(x),set())
    if len(choices)==1 and x.get("thumb","").endswith("/worldtv-local-art/tv.png"):
        x.set("thumb",next(iter(choices))); changed+=1
if changed:
    d=Path(tempfile.mkdtemp(prefix="restore69.",dir=l))
    shutil.copy2(p,d/"favourites.before.xml")
    tmp=p.with_name("favourites.restore69.tmp")
    r.write(tmp,encoding="utf-8",xml_declaration=True)
    assert before==[key(x) for x in ET.parse(tmp).getroot().findall("favourite")]
    os.chmod(tmp,p.stat().st_mode&0o777); os.replace(tmp,p)
    print("復元前バックアップ:",d)
print("お気に入り件数:",len(a),"今回復元:",changed,"外部画像:",sum("http" in x.get("thumb","").lower() for x in a))
print("仮画像残り:",sum(x.get("thumb","").endswith("/worldtv-local-art/tv.png") for x in a))
g=u/"guisettings.xml"
if g.is_file():
    for x in ET.parse(g).getroot().iter("setting"):
        if x.get("id")=="videoscreen.screenmode":
            print("Kodi保存画面モード:","WINDOW" if x.text=="WINDOW" else "fullscreen/other")
PY
echo '作業69 完了'
)
```

Googleフォームに結果を送る。通常の修復版アイコンと全画面アイコンは同一プロファイルを使用するため、Kodiが前回の画面モードを保存している可能性がある。通常アイコンでも全画面になる場合はKodiの設定→システム→ディスプレイで表示モードをウィンドウに変更するか、XfceのAlt+F11で戻るか確認する。今回のコードでは画面モードは変更しない。フリーズ原因の調査とロゴ復元は分ける。

---

# 作業68 — お気に入りロゴを元に戻す

作業67で外部画像をローカル画像に変更してもフリーズ再発。外部画像参照の置換だけでは改善しなかったので元に戻す。原因は未確定。Kodiの再構築、PVR再設定、既存局の再検証はしない。

Kodiを終了してから以下を1回実行。緊急終了が必要なら既存のアイコンを使用。修復版プロファイル以外は変更しない。作業67のバックアップと現在の局名・再生先・順序が一致する場合だけ元のXMLを復元する。異なる場合はお気に入りの追加・変更を失わないよう停止する。


```bash
(
set -eu
umask 077
L="$HOME/.local/state/worldtv"
H="$(cat "$L/play61-profile.txt")"
case "$H" in "$L"/play61.*/home) ;; *) echo '想定外のプロファイル'; exit 1;; esac
if pgrep -u "$(id -u)" -x kodi.bin >/dev/null; then echo 'Kodiを先に終了してください'; exit 1; fi
python3 - "$L" "$H/.kodi/userdata/favourites.xml" <<'PY'
from pathlib import Path
import sys, xml.etree.ElementTree as ET, shutil, tempfile, os
l,p=map(Path,sys.argv[1:])
files=sorted(l.glob("fav67.*/favourites.before.xml"), key=lambda f:f.stat().st_mtime, reverse=True)
if not files: raise SystemExit("作業67のバックアップなし")
src=files[0]
def read(f):
    a=ET.parse(f).getroot().findall("favourite")
    return [(x.get("name"),x.text) for x in a],sum("http" in x.get("thumb","").lower() for x in a)
old,n=read(src); now,m=read(p)
if old!=now or not old or not n: raise SystemExit("登録内容が異なるか元画像がありません。変更せず停止")
d=Path(tempfile.mkdtemp(prefix="restore68.",dir=l))
shutil.copy2(p,d/"favourites.before.xml")
tmp=p.with_name("favourites.restore68.tmp")
shutil.copy2(src,tmp); os.replace(tmp,p)
print("お気に入り維持:",len(old),"元の外部画像参照復元:",n)
print("復元前バックアップ:",d)
PY
echo '作業68 完了'
)
```

結果をGoogleフォームへ。今回は復元のみ。作業64を含め追加の描画設定変更は自動実行しない。安定視聴を優先し、お気に入りで固まる場合は当面テレビ一覧またはビデオの既知の試聴局を使う。原因調査は別途、実際にフリーズした瞬間のスレッド・描画・PVR動作を確認してから進める。

---

# 作業67 — お気に入り画面の外部画像参照を切り分け

作業66実測：21件すべてPlayMedia/PVR参照、外部thumb参照21件。ログにimage/curl/error多数。原因は未確定だが、まずお気に入りのthumbだけローカル画像へ変更する。局名・再生先・件数・順序は維持、PVR・EPG・ネットワーク変更なし。局ロゴは一時的に共通TVアイコンになる。元XMLはバックアップする。

Kodiを完全終了してから実行する。固まっている場合は既存の緊急終了を使用。

```bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/964fb864a9be37b741d7dd7a6ebb783989f15b3f/hp-kodi-67.sh' -o /tmp/hp-kodi-67.sh && bash -n /tmp/hp-kodi-67.sh && bash /tmp/hp-kodi-67.sh
```

結果をGoogleフォームに送る。修復版を起動し、お気に入りで数局移動し視聴する。再発したら画像以外の原因も検討する。作業64は今は実行不要。復元はKodi停止中に表示されたバックアップXMLを元の修復版favourites.xmlへコピー。

テレビ端切れ：HDMI-1、1920x1080 60Hzで出力。xrandrにunderscan等の補正プロパティは出ていない。まずテレビ側の画面サイズ/PCモードを確認する。テレビ側で解決しない場合は機種と切れる幅を確認してLinux側の可逆補正を検討。現段階で解像度は変更しない。

---

# 作業66 — テレビの端切れ・お気に入り画面のフリーズ

テレビ接続・HDMI音声出力成功との報告。デスクトップから端が切れるのでKodiのキャリブレーションではなくテレビのオーバースキャンを先に確認する。テレビの画面サイズをドットバイドット／フルピクセル／ジャストスキャン等へ。HDMI入力をPCモードにできる機種ではそれも候補。解像度をむやみに下げない。

お気に入り操作で固まりやすいとの新情報。作業64の画面合成・VAAPI変更はまだ必要と決めない。お気に入り画面の左側メニューで一覧表示に切り替えられるなら試す。固まる場合は無理に開き直さずテレビメニューから視聴。お気に入り21件と既存プロファイルは消さない。

テレビ側で端切れを解消できない場合、またはお気に入りフリーズの原因確認が必要な場合は、以下を1回だけ実行。Kodi停止前でも実行可能な読み取り専用診断。URL・ログ原文・EDIDは出力しない。


```bash
(
echo '=== 映像出力 ==='
timeout 5 xrandr --prop | grep -E ' connected| disconnected|^[[:space:]]+[0-9]+x[0-9]+|underscan|hborder|vborder|scaling mode' | head -n 65
echo '=== Kodiプロファイルとお気に入り ==='
python3 - <<'PY'
from pathlib import Path
import xml.etree.ElementTree as ET
from collections import Counter
h=Path.home()
p=Path((h/".local/state/worldtv/play61-profile.txt").read_text().strip())/".kodi"
f=p/"userdata/favourites.xml"
if f.is_file():
    a=ET.parse(f).getroot().findall("favourite")
    print("お気に入り件数",len(a))
    print("操作種別",dict(Counter((x.text or "").split("(")[0][:40] for x in a if "(" in (x.text or ""))))
    print("thumbあり",sum(bool(x.get("thumb")) for x in a))
    print("外部画像参照",sum("http" in x.get("thumb","").lower() for x in a))
    print("PVR参照",sum("pvr://" in (x.text or "").lower() for x in a))
for f in [p/"temp/kodi.log",p/"temp/kodi.old.log"]:
    if not f.is_file(): continue
    a=f.read_text(errors="replace").splitlines()[-200:]
    keys=("favourite","texture","image","thumbnail","curl","PVR","VAAPI","GLX","XRANDR","error")
    print(f.name,{k:sum(k.lower() in x.lower() for x in a) for k in keys})
    for x in a[-12:]:
        print("last",x.split()[0] if x.split() else "",",".join(k for k in keys if k.lower() in x.lower()))
PY
echo '=== 作業66 終了（設定変更なし） ==='
)
```

Googleフォームに結果を送る。テレビで端切れが解消済みなら映像出力の変更は不要。お気に入りの画像やPVR参照を確認してから必要最小限の変更を決める。作業65は再実行不要。自動起動は引き続き保留。

---

# 作業65 — テレビ接続前の電源設定

作業64はKodiが安定している限り実行不要。作業09の実測でAC電源時の自動スリープを無効化（Xfce 4.18.3、30→14）していた。今回はテレビ専用運用のため30分に戻す。Kodi本体とネットワークには触れない。


```bash
(
set -eu
c=xfce4-power-manager
p=/xfce4-power-manager
echo '=== 作業65 電源設定 ==='
xfconf-query -c "$c" -p "$p/inactivity-on-ac" -s 30
xfconf-query -c "$c" -p "$p/lock-screen-suspend-hibernate" -s false
xfconf-query -c "$c" -lv
echo '=== 作業65 完了 ==='
xfce4-power-manager-settings >/dev/null 2>&1 &
)
```

電源管理画面のAC電源時の非操作30分の動作が「サスペンド」であることを確認する。動画視聴中の画面消灯・スリープ抑止はKodiや電源管理の動作に依存するため、実測が必要。必要なら画面のPresentation mode等の設定を確認するが、常時スリープ抑止は設定しない。Kodiを通常終了してLinuxのメニューからサスペンドを1回実行し、USBキーボードで復帰する。反応しなければPC電源ボタンを短く押す。復帰後に修復版Kodiを開き、再生を確認する。作業65の結果と復帰の可否をGoogleフォームへ。安定していれば通常シャットダウンしてテレビへ接続。自動起動の再設定、作業62〜64の再実行は不要。

---

# 作業64 — ウィンドウでも起こる画面フリーズへの対策

作業63は成功。fcitx5がロックFD9を保持していたことを実測し、修正済み。再起動不能の原因とは別に、今回は全画面切替前のウィンドウ状態でフリーズが再発。全画面特有という前提を撤回する。フリーズの原因は未確定。62/63の再実行は不要。

今回だけ、Xfceのコンポジタ（画面合成）とKodiのVAAPI動画デコードを無効にして描画系を切り分ける。正常な状態を保存してから変更する。ソフトウェアOpenGLへの変更、チャンネル再構築、PVR変更はしない。Kodiが固まって残存している場合は状態を記録してから停止。診断結果は配信URLを出さない。

```bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/adc53ee7116607495f655ea4686b577496adca16/hp-kodi-64.sh' -o /tmp/hp-kodi-64.sh && bash -n /tmp/hp-kodi-64.sh && bash /tmp/hp-kodi-64.sh
```

作業64の結果をGoogleフォームに送る。修復版（全画面ではない方）を開き、最大化せず操作する。安定してから最大化・枠なし表示を検討する。まだ固まる場合はこれ以上同種のKodi起動試験を繰り返さず、ログを分析し、今日の暫定視聴方法を検討する。自動起動は停止のまま。復元する場合は表示されたバックアップ内のguisettings.before.xmlとcompositing.before.txtを使用。Kodi停止中にのみ復元する。

---

# 作業63 — 起動復旧とテレビ接続前の実用優先設定

2026-12-05 21:42:04の実測：62初回はコード0・自動起動設定済み、その後2回コード1。利用者報告は全画面で画面が固まるがキー音は鳴り、デスクトップへ戻って緊急終了。起動用flockのFDがfcitx5等に継承されロックが残る可能性を確認した（実機の保持プロセスは今回確認）。全画面フリーズの原因は未確定。

今回は正常終了した作業61の既存プロファイルを保ち、全画面の強制起動を避ける。62の自動起動だけ一時停止する。メモリ・ディスク・CPU・ロック保持者を診断し、ランチャーのFD継承を修正、画面モードをWINDOWに設定。元Kodi、PVR、局一覧、お気に入りは変更しない。

```bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/189473b07a9685157b17ba57f38f44c17723a5fc/hp-kodi-63.sh' -o /tmp/hp-kodi-63.sh && bash -n /tmp/hp-kodi-63.sh && bash /tmp/hp-kodi-63.sh
```

結果をGoogleフォームに送る。その後Linuxを通常再起動して残存ロックを解放し、デスクトップの「Kodi 修復版」（全画面ではない方）を開く。ウィンドウの最大化で視聴。Kodi独自の全画面は一旦使わない。正常に視聴できればテレビへ接続する。自動起動・スリープなど追加調整は安定視聴後。作業62以前は再実行不要。

---

# HP COMMAND BOARD — 作業62：テレビ接続前の最終セットアップ

2026-12-05 / **本日で一旦完成。過去の作業51〜61や既存放送局の再検証は実行不要。**

作業61は正常終了コード0、Kodi停止、TV登録11,493、お気に入り21、PVR有効を実測済み。修復版は play61-profile.txt が指す既存の正常環境を使い続ける。新しいコピーは作らない。放送局探索はWork担当。

## 1. 現在のモニターで全画面と自動起動を仕上げる

Kodiを閉じて、下記を一度実行。修復版全画面が開く。テレビメニューから既知の局を再生、上下キーやEnter、Esc、音量、X停止、電源メニューのExitを確認する。Ctrl+F8は未確認のため使わなくてよい。時間制限なし。Exitで固まる場合はAlt+Tabから既存の緊急終了を使用し、その結果を報告する。


```bash
bash <<'FINAL62'
set -eu
B="$HOME/.local/bin/worldtv-kodi-trial61"
S="$HOME/.local/state/worldtv/play61-profile.txt"
D="$HOME/Desktop/worldtv-trial61-fullscreen.desktop"
A="$HOME/.config/autostart"
T="$A/worldtv-repaired-fullscreen.desktop"
test -x "$B" && test -f "$S" && test -f "$D" && test -d "$(cat "$S")/.kodi/userdata"
if pgrep -u "$(id -u)" -x kodi.bin >/dev/null; then echo 'Kodiを先に終了'; exit 1; fi
echo '全画面確認：視聴・停止・Exitで終了'
set +e; "$B" fullscreen; C=$?; set -e
echo "終了コード: $C"
if [ "$C" != 0 ] || pgrep -u "$(id -u)" -x kodi.bin >/dev/null; then echo '通常終了未確認。自動起動は変更しません'; exit 1; fi
mkdir -p "$A"
for f in "$A"/*.desktop; do
  [ -f "$f" ] || continue
  [ "$f" = "$T" ] && continue
  if grep -qiE '^Exec=.*(kodi|worldtv)' "$f"; then echo "既存の自動起動設定あり: $(basename "$f")。競合回避のため追加せず"; exit 0; fi
done
if [ -e "$T" ] && ! cmp -s "$D" "$T"; then echo '同名設定が存在するため変更せず'; exit 0; fi
if [ ! -e "$T" ]; then install -m 644 "$D" "$T"; fi
echo '修復版全画面のログイン時自動起動: 設定済み'
echo '作業62 完了（元Kodi・チャンネル・お気に入り・電源設定は未変更）'
FINAL62
```

終了コード0なら、ログイン時の修復版全画面自動起動を設定する。OSの自動ログイン設定は変更しない。既存のKodi自動起動項目があれば上書きせず止める。自動起動をやめたい場合は「セッションと起動」→「自動開始アプリケーション」で該当項目を無効にできる。

## 2. スリープ運用と操作確認（現在のモニター）

- 既存の自動サスペンド30分・画面消灯・ロックなしの方針を維持。電源設定を一からやり直さない。
- 修復版全画面を開き、視聴を停止した状態でLinuxのサスペンドを一度実施。USBキーボードまたは使用予定のリモコンで復帰できるか確認（反応しなければPCの電源ボタンを短く押す）。復帰後に選局・音声・通常終了ができるか確認。
- 今日使う操作機器で上下左右、決定、戻る、音量、選局を確認する。未購入のリモコン、スマホ操作、ショートカットの最適化は後日でよい。既存のキーは無理に変更しない。
- 1回だけ再起動してログインし、修復版Kodiが自動起動することを確認。ログイン画面が出る場合は通常のログインを行う。自動ログインは必要になったときだけ別途設定する。
- 以上ができたら、作業62のターミナル出力と、全画面・復帰・自動起動の可否をGoogleフォームに送る。作業61以前のコードは不要。

## 3. 最後にテレビへ接続

ここまでできてから、HPを通常シャットダウンしてテレビへ移す。DisplayPort→HDMI変換とHDMIケーブル、既存の隔離LAN、電源を接続。テレビのHDMI入力を選択。解像度・画面のはみ出し・テレビの音声出力を実機で確認する。必要ならLinuxのディスプレイ設定とKodiの音声出力先だけを調整する。ネットワークやKodiプロファイルを作り直さない。

今日の完成条件は「修復版で視聴でき、操作でき、停止・終了でき、普段の起動またはスリープ復帰で使える」。接続後に映像と音声が出れば一旦完成。未発見局の調査・追加、EPG拡充、SSD交換、GitHub履歴修正、追加アドオン、PVR再構築は今日の条件に含めない。

## Workとの分担

Workは未発見の実在放送局と未発見の正規配信経路を調査する。既知のURLの再検証や成功局の再探索は不要。新規候補をまとめて準備し、後日HPで実再生検証を行う。本日のセットアップと並行させない。HP-COMMANDS.mdや修復版Kodi設定はWork側では変更しない。

---

## 作業61以前（履歴・再実行不要）

# HP COMMAND BOARD

更新：2026-12-04 / 作業61 — 時間制限なしの通常終了試験

作業60の実測：TV登録11493/11493、局ID・名前の一意な組11466一致、お気に入り21/21、PVR有効。利用者から再生成功の報告あり。ただし終了コード124、残存プロセスを停止したため通常終了は未確認。会話中に5分の制限に達した可能性もあるので今回は時間制限を撤廃。元Kodiは変更しない。

```bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/2d9d60008f6ee46c4053c09b967896e6cff3dbc7/hp-kodi-61.sh' -o /tmp/hp-kodi-61.sh && bash -n /tmp/hp-kodi-61.sh && bash /tmp/hp-kodi-61.sh
```

今回はホームの「テレビ」から映る局を1つ選び、Xで再生停止、電源メニューのExitでKodiを終了する。Xは再生停止でありKodi終了ではない。時間制限なし。Exitを押して15秒以上固まる場合はAlt+Tabでデスクトップへ戻り、既存の「Kodi 緊急終了」を使用する。通常終了コード0でプロセス残存なしの場合のみ、修復版アイコン2個を作成する。結果をGoogleフォームへ。ショートカットの修正は別途。元Kodiと以前のアイコンは維持。

---

## 作業60（記録）

# HP COMMAND BOARD

更新：2026-12-04 / 作業60 — 実再生・終了試験、修復版アイコン

作業59は利用者から通常終了の報告あり。Googleフォーム未着のため、保存済みの試験環境から登録局・お気に入りの件数・PVRを確認してから進めます。復元不足の場合は起動せず報告。元Kodiには変更なし。

```bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/8ac726ac3c747fca21fe8e8e96f79b2f9bbe1738/hp-kodi-60.sh' -o /tmp/hp-kodi-60.sh && bash -n /tmp/hp-kodi-60.sh && bash /tmp/hp-kodi-60.sh
```

起動したら Ctrl+F8 または Videos > Files > 33 Direct test > 00 WATCH NOW から既知の1局を選んで映像と音声を確認。Xで停止し、ホームのExitで終了。5分の試験制限。正常終了（終了コード0）かつプロセスが残っていない場合にのみ、別プロファイルを利用する「Kodi 修復版」「Kodi 修復版 全画面」の起動アイコンを作る。こちらの起動アイコンには時間制限なし。既存Kodi・既存アイコンは消さない。実再生の成功は目視確認が必要。全画面の動作も次に確認する。

Googleフォームに結果を送り、映像・音声・通常終了の可否も添えてください。

---

## 作業59（記録）

# HP COMMAND BOARD

更新：2026-12-04 / 作業59

作業57の正常終了（終了コード0）を確認済み。作業58の報告には入力コードだけが残り、実行結果がありません。長いコピペを避けるため、短いダウンロード＋実行へ変更。希望226枠は回収済みなので再出力しません。

以下を一度だけ実行してください。端末がまだ > 表示なら Ctrl+C で入力を中止し、通常のプロンプトに戻ってから実行します。作業57のTV登録・局ID一致・有効アドオン・GUI設定IDの差分を確認し、条件を満たせば別コピーでお気に入りとキーマップを追加してKodiを起動します。復元不足なら起動せず結果を出して停止します。元のKodiは編集しません。

```bash
curl --proto '=https' -fSs --connect-timeout 8 --max-time 30 --max-filesize 1000000 'https://raw.githubusercontent.com/wayanhiro/world-tv/f5734ccb8cddcfed549211fdf002c6a3b21318de/hp-kodi-59.sh' -o /tmp/hp-kodi-59.sh && bash -n /tmp/hp-kodi-59.sh && bash /tmp/hp-kodi-59.sh
```

起動したらTV一覧・お気に入りを確認してExit。起動しなくても末尾の結果をGoogleフォームへ。今回は226枠の長い出力はありません。

---

## 作業58（再実行不要）

# HP COMMAND BOARD

更新：2026-12-04 / 作業58 — 正常終了環境の確認と必要な操作設定の復元試験

作業57で終了できたとの報告。PVRが実際にロードされたか、チャンネル数が維持されているかは確認が必要。今回は作業57の環境を読み取り、TV登録数を確認したうえで、お気に入り・キーマップだけを別の試験コピーに復元する。本番の ~/.kodi は一切変更しない。希望226枠も同じ実行結果に出力する。

~~~bash
bash <<'TEST58'
set -eu
umask 077
R="$HOME"
U="$(id -u)"
L="$R/.local/state/worldtv"
B="$R/.local/bin"
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    echo 'Kodiがまだ起動中です。終了してから実行してください。'
    exit 1
fi
P="$(find "$L" -maxdepth 1 -type d -name 'pvr57.*' -printf '%T@ %p\n' | sort -nr | head -1 | cut -d' ' -f2-)"
test -n "$P" && test -d "$P/home/.kodi" || { echo '作業57の環境なし'; exit 1; }
echo '=== 希望226枠（Work共有用・URLなし） ==='
python3 - <<'PY'
import csv
from pathlib import Path
p=Path.home()/"Desktop/World TV/15 Priority shortlist.csv"
with p.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
if len(rows)!=226 or len({r["rank"] for r in rows})!=226: raise SystemExit("希望枠不一致")
for r in rows:
    print(" | ".join(" ".join(str(x).split()) for x in [r["rank"],r.get("representative_country",""),r["name"]]))
print("=== 希望226枠ここまで ===")
PY
echo '=== 作業57の登録状態 ==='
python3 - "$P/home/.kodi/userdata/Database" "$R/.kodi/userdata/Database" <<'PY'
from pathlib import Path
import sqlite3,sys,re
def count(p):
    ds=[x for x in Path(p).glob("TV*.db") if re.fullmatch(r"TV\d+\.db",x.name)]
    if not ds: return 0
    db=max(ds,key=lambda x:int(x.stem[2:]))
    with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True,timeout=5) as c:
        return c.execute("select count(*) from channels where bIsRadio=0").fetchone()[0]
def pvr(p):
    ds=[x for x in Path(p).glob("Addons*.db") if re.fullmatch(r"Addons\d+\.db",x.name)]
    if not ds: return None
    db=max(ds,key=lambda x:int(x.stem[6:]))
    with sqlite3.connect(db.resolve().as_uri()+"?mode=ro",uri=True,timeout=5) as c:
        return c.execute("select enabled from installed where addonID=?",("pvr.iptvsimple",)).fetchone()
n=count(sys.argv[1]); old=count(sys.argv[2]); enabled=pvr(sys.argv[1])
print("作業57 TV登録数:",n,"元のTV登録数:",old)
print("作業57 PVR有効:",enabled)
if not enabled or not enabled[0] or n==0 or (old and n<old):
    raise SystemExit("PVRまたは登録局の復元が未完了。ここで試験を中止。Googleフォームにこの結果を送ってください。")
PY
T="$(mktemp -d "$L/restore58.XXXXXX")"
H="$T/home"
cp -a "$P/home" "$H"
for f in favourites.xml keymaps; do
    if [ -e "$R/.kodi/userdata/$f" ]; then
        cp -a "$R/.kodi/userdata/$f" "$H/.kodi/userdata/"
    fi
done
if [ -n "$(find "$H" -type l -print -quit)" ]; then
    echo 'シンボリックリンク検出。起動中止。'
    exit 1
fi
A="${XAUTHORITY:-$R/.Xauthority}"
restore=0
if pgrep -u "$U" -x fcitx5 >/dev/null; then restore=1; fi
restore_input() {
    if [ "$restore" = 1 ] && ! pgrep -u "$U" -x fcitx5 >/dev/null; then
        fcitx5 -d >/dev/null 2>&1 || true
    fi
}
trap restore_input EXIT
if [ "$restore" = 1 ]; then
    fcitx5-remote -e >/dev/null 2>&1 || true
    sleep 1
    pkill -TERM -u "$U" -x fcitx5 2>/dev/null || true
fi
echo '=== 作業58 TV＋お気に入り＋キーマップで起動 ==='
echo 'テレビ一覧とお気に入りを確認し、通常終了。動画はまだ再生しない。'
set +e
timeout -k 8s 180s env -u LIBGL_ALWAYS_SOFTWARE HOME="$H" KODI_DATA="$H/.kodi" XDG_CONFIG_HOME="$H/.config" XDG_DATA_HOME="$H/.local/share" XDG_CACHE_HOME="$H/.cache" XAUTHORITY="$A" XMODIFIERS=@im=none kodi > "$T/console.txt" 2>&1
C=$?
set -e
echo "終了コード: $C"
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    pkill -TERM -u "$U" -x kodi.bin || true
    sleep 4
    if pgrep -u "$U" -x kodi.bin >/dev/null; then
        pkill -KILL -u "$U" -x kodi.bin || true
        sleep 2
    fi
fi
pgrep -u "$U" -x kodi.bin || echo 'Kodi停止済み'
echo "試験保存先: $T"
echo '作業58 完了'
TEST58
~~~

作業57または58の実行結果をGoogleフォームに送ってください。希望226枠の先頭から末尾まで入っていればWork共有も可能。作業58でTV登録数が不足して中止された場合は失敗ではなく、PVR復元を先に修正する判断材料です。元環境のTV登録数だけでは同一チャンネルやお気に入りの動作を保証できないため、試験中に一覧とお気に入りの表示を確認してください。

---

## 作業57（記録）

# HP COMMAND BOARD

更新：2026-12-04 / 作業57 — 正常終了した空のKodiを基準にPVRのみ復元する試験

作業56はPVR無効化を確認したが、グレー画面・タイムアウト124・Kodi残存。通常終了の操作まで正常にできなかったため、PVRが原因かどうかはまだ断定できない。作業55の独立環境を基準にして、通常のKodiデータは一切編集せず、PVRだけ追加した環境で比較する。今回の通常報告に希望226枠もまとめて出力する（別作業不要、局名・国・順位のみ）。

以下をまとめて実行。起動したらテレビ一覧が出るか確認し、動画再生せず通常終了。必要ならPVR Simple Clientのみ有効化、他のアドオンはNo。グレー画面になったらデスクトップの端末へ戻る。180秒で自動的に終了を試みる。

~~~bash
bash <<'TEST57'
set -eu
umask 077
R="$HOME"
U="$(id -u)"
L="$R/.local/state/worldtv"
B="$R/.local/bin"
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    timeout -k 3s 20s "$B/worldtv-kodi-recover" || true
    if pgrep -u "$U" -x kodi.bin >/dev/null; then
        pkill -TERM -u "$U" -x kodi.bin || true
        sleep 3
        pkill -KILL -u "$U" -x kodi.bin || true
        sleep 2
    fi
fi
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    echo 'Kodi残存、試験中止'
    exit 1
fi
echo '=== 希望226枠（Work共有用・URLなし） ==='
python3 - <<'PY'
import csv
from pathlib import Path
p=Path.home()/"Desktop/World TV/15 Priority shortlist.csv"
with p.open(encoding="utf-8-sig",newline="") as f: rows=list(csv.DictReader(f))
if len(rows)!=226 or len({r["rank"] for r in rows})!=226: raise SystemExit("希望枠不一致")
for r in rows:
    print(" | ".join(" ".join(str(x).split()) for x in [r["rank"],r.get("representative_country",""),r["name"]]))
print("=== 希望226枠ここまで ===")
PY
CLEAN="$(find "$L" -maxdepth 1 -type d -name 'clean55.*' | sort | tail -1)"
test -n "$CLEAN" && test -d "$CLEAN/home/.kodi" || { echo '作業55環境がありません'; exit 1; }
T="$(mktemp -d "$L/pvr57.XXXXXX")"
H="$T/home"
cp -a "$CLEAN/home" "$H"
P="$R/.kodi/userdata/addon_data/pvr.iptvsimple"
test -d "$P" || { echo '元のPVR設定がありません'; exit 1; }
mkdir -p "$H/.kodi/userdata/addon_data"
cp -a "$P" "$H/.kodi/userdata/addon_data/"
if [ -n "$(find "$H" -type l -print -quit)" ]; then
    echo 'コピーにシンボリックリンクがあるため中止'
    exit 1
fi
python3 - "$H/.kodi/userdata/Database" <<'PY'
import sqlite3,sys,re
from pathlib import Path
p=Path(sys.argv[1])
dbs=[x for x in p.glob("Addons*.db") if re.fullmatch(r"Addons\d+\.db",x.name)]
if not dbs: raise SystemExit("試験環境のアドオンDBなし")
db=max(dbs,key=lambda x:int(x.stem[6:]))
with sqlite3.connect(db) as c:
    cols={x[1].lower() for x in c.execute("pragma table_info(installed)")}
    if not {"addonid","enabled"}<=cols: raise SystemExit("DB形式不明")
    n=c.execute("update installed set enabled=1 where addonID=?",("pvr.iptvsimple",)).rowcount
    c.commit()
    print("PVR有効化行数:",n)
    if not n: print("起動後にPVR Simple Clientだけ有効化してください")
PY
A="${XAUTHORITY:-$R/.Xauthority}"
restore=0
if pgrep -u "$U" -x fcitx5 >/dev/null; then restore=1; fi
restore_input() {
    if [ "$restore" = 1 ] && ! pgrep -u "$U" -x fcitx5 >/dev/null; then
        fcitx5 -d >/dev/null 2>&1 || true
    fi
}
trap restore_input EXIT
if [ "$restore" = 1 ]; then
    fcitx5-remote -e >/dev/null 2>&1 || true
    sleep 1
    pkill -TERM -u "$U" -x fcitx5 2>/dev/null || true
fi
echo '=== 作業57 空の環境＋PVRで起動 ==='
set +e
timeout -k 8s 180s env -u LIBGL_ALWAYS_SOFTWARE HOME="$H" KODI_DATA="$H/.kodi" XDG_CONFIG_HOME="$H/.config" XDG_DATA_HOME="$H/.local/share" XDG_CACHE_HOME="$H/.cache" XAUTHORITY="$A" XMODIFIERS=@im=none kodi > "$T/console.txt" 2>&1
C=$?
set -e
echo "終了コード: $C"
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    echo 'Kodi残存：自動回復'
    pkill -TERM -u "$U" -x kodi.bin || true
    sleep 4
    if pgrep -u "$U" -x kodi.bin >/dev/null; then
        pkill -KILL -u "$U" -x kodi.bin || true
        sleep 2
    fi
fi
pgrep -u "$U" -x kodi.bin || echo 'Kodi停止済み'
python3 - "$H/.kodi/temp/kodi.log" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
if p.exists():
    lines=p.read_text(errors="replace").splitlines()
    for i,line in enumerate(lines[-30:],max(1,len(lines)-29)):
        hits=[k for k in ("XRANDR","PVR","IPTV","shutdown","destroy","stop","exit","error","fatal","windowing") if k.lower() in line.lower()]
        if hits: print("log",i,",".join(hits))
else: print("試験ログなし")
PY
echo '作業57 完了'
echo "試験保存先: $T"
TEST57
~~~

Googleフォームには実行結果を希望226枠の先頭から末尾までまとめて送信する（従来の報告一回で兼用）。Exitを押せたか、TV一覧が出たかも分かれば添える。元のKodi、PVR、11,462件、お気に入りを編集していない。PVR設定が参照する元のM3Uは読み取りのみ。試験中は再生、録画、設定変更は行わない。

---

## 作業56（記録）

# HP COMMAND BOARD

更新：2026-12-04 / 作業57 — 既存データを維持しGUI設定だけ初期状態に戻す試験

Googleフォーム確認済み：作業55は終了コード0、XRANDRの次にexit、OSミュートなし。作業56はPVR無効のコピーでグレー画面、124、プロセス残存。作業56では通常終了操作を完了できていないため、PVR単独原因を完全には除外できません。今回は作業55の正常終了したGUI設定を既存環境のコピーに移し、PVRを有効なまま比較します。本番の ~/.kodi、M3U、お気に入りは変更しません。

~~~bash
bash <<'TEST57'
set -eu
umask 077
R="$HOME"
U="$(id -u)"
L="$R/.local/state/worldtv"
B="$R/.local/bin"
# 作業56から残ったKodiだけ停止。X11全体やOSは停止しない。
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    pkill -TERM -u "$U" -x kodi.bin || true
    for i in 1 2 3 4 5; do
        pgrep -u "$U" -x kodi.bin >/dev/null || break
        sleep 1
    done
    if pgrep -u "$U" -x kodi.bin >/dev/null; then
        pkill -KILL -u "$U" -x kodi.bin || true
        sleep 2
    fi
fi
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    echo 'Kodi残存のため中止'
    exit 1
fi
S="$L/clean55.uH9wk0/home/.kodi/userdata/guisettings.xml"
test -s "$S" || { echo '正常終了した作業55のGUI設定が見つかりません'; exit 1; }
test -s "$R/.kodi/userdata/guisettings.xml"
T="$(mktemp -d "$L/gui57.XXXXXX")"
H="$T/home"
mkdir -p "$H/.config" "$H/.local/share" "$H/.cache"
need="$(du -sk "$R/.kodi" | cut -f1)"
free="$(df -Pk "$T" | awk 'END {print $4}')"
if [ "$free" -lt "$((need+1048576))" ]; then
    echo '空き容量不足。元データ未変更。'
    exit 1
fi
cp -a "$R/.kodi" "$H/.kodi"
if [ -n "$(find "$H/.kodi" -type l -print -quit)" ]; then
    echo 'シンボリックリンクが存在するため中止'
    exit 1
fi
G="$H/.kodi/userdata/guisettings.xml"
python3 - "$G" "$S" <<'PY'
import sys,xml.etree.ElementTree as ET
def values(p):
    return {e.get("id"):e.text or "" for e in ET.parse(p).iter("setting") if e.get("id")}
a,b=map(values,sys.argv[1:])
print("=== 画面・入力設定の差分（設定IDのみ） ===")
for k in sorted(a.keys()|b.keys()):
    if k.startswith(("videoscreen.","input.","lookandfeel.","videoplayer.","audiooutput.")) and a.get(k)!=b.get(k):
        print(k)
PY
cp "$G" "$T/original-guisettings.xml"
cp "$S" "$G"
A="${XAUTHORITY:-$R/.Xauthority}"
restore=0
if pgrep -u "$U" -x fcitx5 >/dev/null; then restore=1; fi
restore_input() {
    if [ "$restore" = 1 ] && ! pgrep -u "$U" -x fcitx5 >/dev/null; then
        fcitx5 -d >/dev/null 2>&1 || true
    fi
}
trap restore_input EXIT
if [ "$restore" = 1 ]; then
    fcitx5-remote -e >/dev/null 2>&1 || true
    sleep 1
    pkill -TERM -u "$U" -x fcitx5 2>/dev/null || true
fi
echo '=== 作業57 起動 ==='
echo 'PVR IPTV Simple Clientの有効化を聞かれたら Yes、それ以外は No。'
echo 'ホーム画面から通常終了を試してください。再生・設定変更は不要です。'
set +e
timeout -k 8s 180s env -u LIBGL_ALWAYS_SOFTWARE HOME="$H" KODI_DATA="$H/.kodi" XDG_CONFIG_HOME="$H/.config" XDG_DATA_HOME="$H/.local/share" XDG_CACHE_HOME="$H/.cache" XAUTHORITY="$A" XMODIFIERS=@im=none kodi > "$T/console.txt" 2>&1
C=$?
set -e
echo "終了コード: $C"
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    echo 'Kodi残存。試験を停止します。'
    pkill -TERM -u "$U" -x kodi.bin || true
    sleep 3
    if pgrep -u "$U" -x kodi.bin >/dev/null; then
        pkill -KILL -u "$U" -x kodi.bin || true
        sleep 1
    fi
fi
pgrep -u "$U" -x kodi.bin || echo 'Kodi停止済み'
python3 - "$H/.kodi" <<'PY'
import sys,sqlite3
from pathlib import Path
p=Path(sys.argv[1])
dbs=sorted((p/"userdata/Database").glob("Addons*.db"))
if dbs:
    try:
        with sqlite3.connect(dbs[-1].as_uri()+"?mode=ro",uri=True) as c:
            print("PVR状態:",c.execute("select addonID,enabled from installed where addonID like 'pvr.%'").fetchall())
    except sqlite3.Error: print("PVR状態取得不可")
f=p/"temp/kodi.log"
if f.exists():
    lines=f.read_text(errors="replace").splitlines()
    for i,line in enumerate(lines[-35:],max(1,len(lines)-34)):
        hits=[k for k in ("XRANDR","PVR","IPTV","shutdown","destroy","stop","exit","error","fatal","windowing") if k.lower() in line.lower()]
        if hits: print("log",i,",".join(hits))
else: print("試験ログなし")
PY
echo '作業57 完了'
echo "試験保存先: $T"
TEST57
~~~

起動時にPVR IPTV Simple Clientだけは有効化してください。チャンネル読み込みが終わりホーム画面が操作可能になったら通常終了。タイムアウト、起動失敗、通常終了の区別をGoogleフォームに送ってください。設定変更はコピーのみです。作業57の成功後も、元環境への反映は別途バックアップと確認を行います。作業56のコピーに残る絶対パス参照の可能性もあるため試験中に再生・設定変更はしません。

---

## 作業56（実施済み）

# HP COMMAND BOARD

更新：2026-12-04 / 作業56 — 既存KodiのコピーでPVRを無効化して終了比較

作業55では空のKodiが終了できたとの報告。元の環境に含まれる設定・アドオン・DBなどが関係している可能性が高まりました。ただし終了コード0での正常終了だったかも確認してください。

今回は既存環境のコピーの中だけでPVRアドオンを無効化し、通常終了を比較します。元の ~/.kodi を直接編集しません。Kodiが起動中の場合は先に終了します。試験用のコピーを保存するため空き容量を確認します。

~~~bash
bash <<'TEST56'
set -eu
umask 077
R="$HOME"
B="$R/.local/bin"
U="$(id -u)"
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    "$B/worldtv-kodi-recover"
fi
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    echo 'Kodiが残っています。試験中止。'
    exit 1
fi
L="$R/.local/state/worldtv"
mkdir -p "$L"
T="$(mktemp -d "$L/pvr56.XXXXXX")"
H="$T/home"
mkdir -p "$H/.config" "$H/.local/share" "$H/.cache"
test -d "$R/.kodi/userdata/Database"
need="$(du -sk "$R/.kodi" | cut -f1)"
free="$(df -Pk "$T" | awk 'END {print $4}')"
if [ "$free" -lt "$((need+1048576))" ]; then
    echo '空き容量不足。元データは未変更。'
    exit 1
fi
echo '=== 既存Kodi環境のコピー ==='
cp -a "$R/.kodi" "$H/.kodi"
if [ -n "$(find "$H/.kodi" -type l -print -quit)" ]; then
    echo 'コピーにシンボリックリンクがあります。安全のため起動せず停止。'
    exit 1
fi
python3 - "$H/.kodi/userdata/Database" <<'PY'
import sqlite3, sys, re
from pathlib import Path
p=Path(sys.argv[1])
dbs=[x for x in p.glob('Addons*.db') if re.fullmatch(r'Addons\d+\.db',x.name)]
if not dbs: raise SystemExit('アドオンDBなし。中止。')
db=max(dbs,key=lambda x:int(x.stem[6:]))
with sqlite3.connect(db) as c:
    cols={x[1].lower() for x in c.execute('pragma table_info(installed)')}
    if not {'addonid','enabled'} <= cols: raise SystemExit('DB形式が異なるため中止。')
    rows=c.execute("select addonID,enabled from installed where addonID like 'pvr.%'").fetchall()
    print('PVR設定（コピーのみ）:',rows)
    if not any(row[1] for row in rows): raise SystemExit('有効なPVRなし。中止。')
    c.execute("update installed set enabled=0 where addonID like 'pvr.%'")
    c.commit()
    print('PVR無効化後:',c.execute("select addonID,enabled from installed where addonID like 'pvr.%'").fetchall())
PY
A="${XAUTHORITY:-$R/.Xauthority}"
restore=0
if pgrep -u "$U" -x fcitx5 >/dev/null; then restore=1; fi
restore_input() {
    if [ "$restore" = 1 ] && ! pgrep -u "$U" -x fcitx5 >/dev/null; then
        fcitx5 -d >/dev/null 2>&1 || true
    fi
}
trap restore_input EXIT
if [ "$restore" = 1 ]; then
    fcitx5-remote -e >/dev/null 2>&1 || true
    sleep 1
    pkill -TERM -u "$U" -x fcitx5 2>/dev/null || true
fi
echo '=== 作業56 PVRなしのコピーで起動 ==='
echo 'アドオンを有効にするか聞かれたら No。ホームからExitを一度押してください。'
set +e
timeout -k 8s 90s env -u LIBGL_ALWAYS_SOFTWARE HOME="$H" KODI_DATA="$H/.kodi" XDG_CONFIG_HOME="$H/.config" XDG_DATA_HOME="$H/.local/share" XDG_CACHE_HOME="$H/.cache" XAUTHORITY="$A" XMODIFIERS=@im=none kodi > "$T/console.txt" 2>&1
C=$?
set -e
echo "終了コード: $C"
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    echo 'Kodiプロセス残存：緊急終了を実行してください'
else
    echo 'Kodiプロセス停止済み'
fi
python3 - "$H/.kodi/temp/kodi.log" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
if p.exists():
    lines=p.read_text(errors='replace').splitlines()
    for i,line in enumerate(lines[-25:],max(1,len(lines)-24)):
        hits=[k for k in ('XRANDR','PVR','IPTV','shutdown','destroy','stop','exit','error','fatal','windowing') if k.lower() in line.lower()]
        if hits: print('log',i,','.join(hits))
else: print('試験ログなし')
PY
echo '作業56 完了'
echo "試験保存先: $T"
TEST56
~~~

実際にExitを押してすぐ終了したか、90秒の制限で停止したかも含め、Googleフォームに結果を送ってください。PVRが無効なためTVメニューが使えないのは正常です。元のKodi起動アイコンでは従来の視聴設定が使えます。試験で正常終了しても、PVRを本番から削除するわけではありません。絶対パスを参照するアドオンもあり得るため試験中は再生・設定変更を行わないでください。

---

## 作業55（記録）

# HP COMMAND BOARD

更新：2026-12-04 / 作業55 — 新規の独立Kodi環境で終了を比較

作業54はソフトウェア描画でも通常終了に失敗。今回は通常の描画に戻し、既存のKodiデータ・PVR設定・ユーザー追加アドオンを読み込まない空のテスト環境で比較します。システムに同梱されたアドオンは残ります。既存の ~/.kodi は移動・削除しません。音量設定は変更しません。

次のブロックをまとめてターミナルへ貼り付けてください。作業54で固まったKodiが残っていれば先に既存の復旧スクリプトで停止します。空のKodiが起動したら、何も設定せず、動画も再生せず、電源メニューの Exit（終了）を一度選んでください。終了しない場合は最大90秒で試験を打ち切り、端末に結果を表示します。

~~~bash
bash <<'TEST55'
set -eu
umask 077
B="$HOME/.local/bin"
U="$(id -u)"
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    "$B/worldtv-kodi-recover"
fi
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    echo 'Kodiが残っています。試験中止。'
    exit 1
fi
R="$HOME"
L="$R/.local/state/worldtv"
mkdir -p "$L"
T="$(mktemp -d "$L/clean55.XXXXXX")"
H="$T/home"
mkdir -p "$H/.kodi" "$H/.config" "$H/.local/share" "$H/.cache"
A="${XAUTHORITY:-$R/.Xauthority}"
restore=0
if pgrep -u "$U" -x fcitx5 >/dev/null; then restore=1; fi
restore_input() {
    if [ "$restore" = 1 ] && ! pgrep -u "$U" -x fcitx5 >/dev/null; then
        fcitx5 -d >/dev/null 2>&1 || true
    fi
}
trap restore_input EXIT
if [ "$restore" = 1 ]; then
    fcitx5-remote -e >/dev/null 2>&1 || true
    sleep 1
    pkill -TERM -u "$U" -x fcitx5 2>/dev/null || true
fi
echo '=== 作業55 空のKodi環境で起動 ==='
echo 'ホーム画面から Exit を押してください。設定・再生は不要。'
set +e
timeout -k 8s 90s env -u LIBGL_ALWAYS_SOFTWARE HOME="$H" KODI_DATA="$H/.kodi" XDG_CONFIG_HOME="$H/.config" XDG_DATA_HOME="$H/.local/share" XDG_CACHE_HOME="$H/.cache" XAUTHORITY="$A" XMODIFIERS=@im=none kodi > "$T/console.txt" 2>&1
C=$?
set -e
echo "終了コード: $C"
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    echo 'Kodiプロセス残存：緊急終了を実行してください'
else
    echo 'Kodiプロセス停止済み'
fi
F="$H/.kodi/temp/kodi.log"
if [ -f "$F" ]; then
    echo '独立環境のログあり'
    python3 - "$F" <<'PY'
import sys
from pathlib import Path
lines=Path(sys.argv[1]).read_text(errors='replace').splitlines()
for i,line in enumerate(lines[-25:],max(1,len(lines)-24)):
    hits=[k for k in ('XRANDR','PVR','IPTV','shutdown','destroy','stop','exit','error','fatal','windowing') if k.lower() in line.lower()]
    if hits:
        print('log',i,','.join(hits))
PY
else
    echo '独立環境のログなし：起動失敗またはデータパス未確認'
fi
if command -v pactl >/dev/null; then
    echo '=== OS音声ミュート状態（読み取りのみ） ==='
    pactl get-sink-mute @DEFAULT_SINK@ 2>/dev/null || true
fi
echo '作業55 完了'
echo "試験ログ: $T"
TEST55
~~~

Googleフォームに末尾の結果を送ってください。終了コード0かつKodi停止なら正常終了の可能性が高く、124/137ならタイムアウト。画面が起動しなかった場合は終了試験として無効です。実際にExitを押せたかも添えてください。空の環境のため既存お気に入り・チャンネルが表示されないのは正常です。元のKodiはそのまま残ります。試験環境は診断用に保存します。

---

## 作業54（実施済み・再実行不要）

# HP COMMAND BOARD

更新：2026-12-04 / 作業54 — Kodi終了フリーズ：グラフィック経路の切り分け

作業53の回答を確認済み。Kodi 20.5 / X11 / Mesa 25.2.8。IPTV終了後のXRANDR付近で停止し、4スレッドが残りSIGKILLが必要でした。最後のログだけでは原因確定できないため、まずIntel/MesaのハードウェアOpenGL経路を一時的に外して比較します。設定やお気に入りを初期化しません。

Kodiを終了した状態で以下をまとめて実行。起動したKodiで動画を再生せず、まずホーム画面から通常終了を一度試してください。終了しなければ既存の緊急終了アイコンを使用します。

~~~bash
bash <<'SETUP54'
set -eu
B="$HOME/.local/bin"
S="$B/worldtv-kodi-start"
test -x "$S" || { echo '作業51の起動スクリプトがありません'; exit 1; }
if pgrep -u "$(id -u)" -x kodi.bin >/dev/null; then
    echo '先にKodi緊急終了を実行してください'
    exit 1
fi
D="$(xdg-user-dir DESKTOP 2>/dev/null || printf '%s/Desktop' "$HOME")"
L="$HOME/.local/state/worldtv/test54"
mkdir -p "$L"
chmod 700 "$L"
echo '=== 描画環境 ==='
if command -v glxinfo >/dev/null; then
    timeout 8 glxinfo -B 2>/dev/null | grep -E 'OpenGL vendor|OpenGL renderer|OpenGL version' || true
    echo 'ソフトウェア描画:'
    timeout 8 env LIBGL_ALWAYS_SOFTWARE=1 glxinfo -B 2>/dev/null | grep -E 'OpenGL vendor|OpenGL renderer|OpenGL version' || true
fi
cat > "$B/worldtv-kodi-test54" <<'SCRIPT'
#!/bin/bash
export LIBGL_ALWAYS_SOFTWARE=1
exec "$HOME/.local/bin/worldtv-kodi-start"
SCRIPT
chmod 700 "$B/worldtv-kodi-test54"
bash -n "$B/worldtv-kodi-test54"
cat > "$D/worldtv-kodi-test54.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Kodi 終了テスト54
Exec="$B/worldtv-kodi-test54"
Icon=kodi
Terminal=false
StartupNotify=false
EOF
chmod +x "$D/worldtv-kodi-test54.desktop"
gio set "$D/worldtv-kodi-test54.desktop" metadata::trusted true 2>/dev/null || true
echo '=== 作業54 テスト起動 ==='
echo 'ホーム画面から通常終了してください。フリーズ時は緊急終了。'
"$B/worldtv-kodi-test54" > "$L/console.txt" 2>&1 &
echo '作業54 起動要求完了'
SETUP54
~~~

結果は「ホーム画面から正常終了できた／できない」「全画面かウィンドウか」の2点。ソフトウェア描画は切り分け専用で、通常視聴用にはまだ採用しません。既存の通常起動・全画面起動アイコンを変更していません。

この試験で改善しなければ次はアドオンを含まない隔離テストプロファイルで比較し、必要に応じてスレッドのスタック情報を調べます。XRANDRやMesaが原因と断定していません。

---

## 作業53（実施済み）

# HP COMMAND BOARD

更新：2026-12-04 / 作業53 — 全画面フリーズからの復旧と原因切り分け

全画面表示で固まったとの報告。キーボード対策済みの起動方式は維持します。Alt+Tab または Ctrl+Alt+D でFirefoxに戻り、以下のブロックをまとめてコピーしてターミナルで実行してください。デスクトップに戻れた場合は既存の緊急終了アイコンでも復旧できます。

~~~bash
bash <<'RECOVER53'
set -u
B="$HOME/.local/bin"
if [ -x "$B/worldtv-kodi-recover" ]; then
    "$B/worldtv-kodi-recover"
else
    echo '作業51の復旧スクリプトが見つかりません'
    exit 1
fi
echo '=== Kodiプロセス ==='
pgrep -u "$(id -u)" -x kodi.bin || echo 'Kodi停止済み'
echo '=== 環境 ==='
printf 'Session: %s\n' "${XDG_SESSION_TYPE:-unknown}"
dpkg-query -W -f='${Package} ${Version}\n' kodi kodi-bin kodi-pvr-iptvsimple libgl1-mesa-dri 2>/dev/null || true
echo '=== 最新診断（URL・ログ原文は表示しない） ==='
python3 - <<'PY'
from pathlib import Path
from collections import Counter
p=Path.home()/'.local/state/worldtv/exit-diagnostics'
ds=sorted(x for x in p.glob('*') if (x/'outcome.txt').is_file())
if not ds:
    print('終了診断なし')
else:
    d=ds[-1]
    print('診断:',d.name)
    print('終了:',(d/'outcome.txt').read_text().strip())
    for t in sorted(d.glob('threads-*.txt')):
        c=Counter()
        for line in t.read_text(errors='replace').splitlines()[1:]:
            a=line.split(maxsplit=4)
            if len(a)>=4:
                c[(a[2],a[3])]+=1
        for (state,wait),n in c.most_common(12):
            print('thread:',state,wait,n)
    f=d/'kodi-tail.txt'
    if f.exists():
        lines=f.read_text(errors='replace').splitlines()
        terms=('XRANDR','PVR','IPTV','CApplication','Windowing','EGL','GLX','VAAPI','DRM','shutdown','destroy','stop','error','fatal')
        for i,line in enumerate(lines[-35:],max(1,len(lines)-34)):
            hits=[t for t in terms if t.lower() in line.lower()]
            if hits: print('log',i,':',','.join(hits))
print('作業53 完了')
PY
RECOVER53
~~~

出力の写真または集計を共有してください。Kodiが停止したことを確認するまでは再起動不要です。全画面化のフリーズと終了時のフリーズが同じ原因かは未確定です。設定、チャンネル、データベースには変更を加えません。

---

## 作業52（記録・再実行不要）

# HP COMMAND BOARD

更新：2026-12-04 / 作業52 — 全画面起動アイコン追加・終了診断確認

作業51はアイコン作成・キー操作成功、通常終了は失敗。Kodiがまだフリーズしている場合は、先に「Kodi 緊急終了」を実行してください。既存の起動方式・お気に入り・PVR・DB・ネットワークは維持します。

次のブロックをまとめて一度実行。

~~~bash
bash <<'SETUP52'
set -eu
B="$HOME/.local/bin"
D="$(xdg-user-dir DESKTOP 2>/dev/null || printf '%s/Desktop' "$HOME")"
S="$B/worldtv-kodi-start"
test -x "$S" || { echo '作業51の起動スクリプトがありません'; exit 1; }
if pgrep -u "$(id -u)" -x kodi.bin >/dev/null; then
    echo '先にKodiを終了してください'
    exit 1
fi
H="$(timeout 8 kodi --help 2>&1 || true)"
if printf '%s\n' "$H" | grep -q -- '--fullscreen'; then
    F=--fullscreen
elif printf '%s\n' "$H" | grep -Eq -- '(^|[[:space:],])-fs([[:space:],]|$)'; then
    F=-fs
else
    echo 'Kodiの全画面起動オプションを確認できません。変更せず停止。'
    exit 1
fi
T="$(mktemp "$B/.worldtv-fullscreen.XXXXXX")"
trap 'rm -f "$T"' EXIT
grep -Fxq 'env XMODIFIERS=@im=none kodi' "$S" || { echo '作業51と起動スクリプトが異なります'; exit 1; }
sed "s/^env XMODIFIERS=@im=none kodi$/env XMODIFIERS=@im=none kodi $F/" "$S" > "$T"
bash -n "$T"
chmod 700 "$T"
mv "$T" "$B/worldtv-kodi-fullscreen"
cat > "$D/worldtv-kodi-fullscreen.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=Kodi 全画面起動
Exec="$B/worldtv-kodi-fullscreen"
Icon=kodi
Terminal=false
StartupNotify=false
EOF
chmod +x "$D/worldtv-kodi-fullscreen.desktop"
gio set "$D/worldtv-kodi-fullscreen.desktop" metadata::trusted true 2>/dev/null || true
echo '作業52 全画面アイコン作成完了'
echo
echo '=== 最新終了診断（URLやログ原文は表示しません） ==='
python3 - <<'PY'
from pathlib import Path
from collections import Counter
p = Path.home()/'.local/state/worldtv/exit-diagnostics'
ds = sorted(x for x in p.glob('*') if x.is_dir())
if not ds:
    print('診断なし：フリーズ時に緊急終了アイコンを使用してください')
else:
    d=ds[-1]
    print('診断時刻:',d.name)
    f=d/'outcome.txt'
    print('終了結果:',f.read_text().strip() if f.exists() else '未記録')
    for t in d.glob('threads-*.txt'):
        counts=Counter()
        for line in t.read_text(errors='replace').splitlines()[1:]:
            a=line.split(maxsplit=4)
            if len(a)>=4:
                counts[(a[2],a[3])]+=1
        print('スレッド状態:',dict(counts))
    f=d/'kodi-tail.txt'
    if f.exists():
        lines=f.read_text(errors='replace').splitlines()
        for word in ('PVR','IPTV','XRANDR','CApplication','shutdown','destroy','stop','error','fatal'):
            indices=[i for i,line in enumerate(lines,1) if word.lower() in line.lower()]
            if indices: print(word, '最終行番号:',indices[-1],'件数:',len(indices))
        print('最終ログ行の時刻:',lines[-1].split()[0] if lines and lines[-1].split() else 'なし')
PY
SETUP52
~~~

末尾の診断集計だけ共有してください。全画面アイコンは通常のKodi起動アイコンと別に追加します。起動時のFcitx5対策は作業51と同じです。終了の根本原因はまだ確定していないため、今回は設定を変更せず診断を回収します。

---

## 作業51（実施済み・再実行不要）

# HP COMMAND BOARD

更新：2026-12-04 / 作業51 — Kodiの起動・キーボード復旧・終了フリーズ対策

作業50の再実行中なら Ctrl+C で止め、プロンプトが戻ってから下のブロックを一度だけ実行してください。Kodiは可能なら終了してから実行。既存のお気に入り、PVR、M3U、DB、ネットワーク設定には触れません。

## 作業51：デスクトップに3つのアイコンを作る

下のブロックを全部コピーしてHPのターミナルに貼り付けます。sudo不要です。

~~~bash
bash <<'SETUP51'
set -eu
B="$HOME/.local/bin"
D="$(xdg-user-dir DESKTOP 2>/dev/null || printf '%s/Desktop' "$HOME")"
mkdir -p "$B" "$D"
command -v kodi >/dev/null || { echo "Kodiの通常版が見つかりません。変更せず停止。"; exit 1; }

cat > "$B/worldtv-kodi-start" <<'SCRIPT'
#!/bin/bash
# 実行中なら二重起動しない
if pgrep -u "$(id -u)" -x kodi.bin >/dev/null; then
    exit 0
fi
restore=0
if pgrep -u "$(id -u)" -x fcitx5 >/dev/null; then
    restore=1
fi
restore_input() {
    if [ "$restore" = 1 ] && ! pgrep -u "$(id -u)" -x fcitx5 >/dev/null; then
        fcitx5 -d >/dev/null 2>&1 || true
    fi
}
trap restore_input EXIT
if [ "$restore" = 1 ]; then
    fcitx5-remote -e >/dev/null 2>&1 || true
    sleep 1
    pkill -TERM -u "$(id -u)" -x fcitx5 2>/dev/null || true
fi
env XMODIFIERS=@im=none kodi
SCRIPT

cat > "$B/worldtv-kodi-keyboard" <<'SCRIPT'
#!/bin/bash
fcitx5-remote -e >/dev/null 2>&1 || true
sleep 1
pkill -TERM -u "$(id -u)" -x fcitx5 2>/dev/null || true
command -v notify-send >/dev/null && notify-send 'World TV' '日本語入力を一時停止しました。Kodiに戻ってキーを確認。必要ならKodiを再起動。' || true
SCRIPT

cat > "$B/worldtv-kodi-recover" <<'SCRIPT'
#!/bin/bash
# 通常終了に失敗した時だけ使用。終了前に診断を保存する。
umask 077
L="$HOME/.local/state/worldtv/exit-diagnostics/$(date +%Y%m%d-%H%M%S)"
mkdir -p "$L"
U="$(id -u)"
mapfile -t P < <(pgrep -u "$U" -x kodi.bin || true)
if [ "${#P[@]}" -eq 0 ]; then
    if ! pgrep -u "$U" -x fcitx5 >/dev/null; then fcitx5 -d >/dev/null 2>&1 || true; fi
    exit 0
fi
for p in "${P[@]}"; do
    ps -L -p "$p" -o pid,tid,stat,wchan:32,comm > "$L/threads-$p.txt" 2>&1
done
tail -n 250 "$HOME/.kodi/temp/kodi.log" > "$L/kodi-tail.txt" 2>/dev/null || true
xrandr --current > "$L/xrandr.txt" 2>&1 || true
if command -v kodi-send >/dev/null; then
    timeout 3 kodi-send --action=Quit > "$L/quit.txt" 2>&1 || true
fi
for i in {1..5}; do
    pgrep -u "$U" -x kodi.bin >/dev/null || break
    sleep 1
done
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    pkill -TERM -u "$U" -x kodi.bin || true
    for i in {1..8}; do
        pgrep -u "$U" -x kodi.bin >/dev/null || break
        sleep 1
    done
fi
if pgrep -u "$U" -x kodi.bin >/dev/null; then
    pkill -KILL -u "$U" -x kodi.bin || true
    echo "SIGKILL required" > "$L/outcome.txt"
else
    echo "Exited before SIGKILL" > "$L/outcome.txt"
fi
if ! pgrep -u "$U" -x fcitx5 >/dev/null; then fcitx5 -d >/dev/null 2>&1 || true; fi
command -v notify-send >/dev/null && notify-send 'World TV' '終了対策を実行しました。診断はHP内に保存。' || true
SCRIPT

for f in "$B/worldtv-kodi-start" "$B/worldtv-kodi-keyboard" "$B/worldtv-kodi-recover"; do
    bash -n "$f"
    chmod 700 "$f"
done

make_icon() {
    local file="$D/$1.desktop"
    cat > "$file" <<EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=$2
Exec="$B/$3"
Icon=$4
Terminal=false
StartupNotify=false
EOF
    chmod +x "$file"
    if command -v gio >/dev/null; then gio set "$file" metadata::trusted true 2>/dev/null || true; fi
}
make_icon worldtv-kodi-start 'Kodi 起動' worldtv-kodi-start kodi
make_icon worldtv-kodi-keyboard 'Kodi キーボード復旧' worldtv-kodi-keyboard input-keyboard
make_icon worldtv-kodi-recover 'Kodi 緊急終了' worldtv-kodi-recover system-shutdown
echo '作業51 アイコン作成完了'
echo "保存先: $D"
SETUP51
~~~

## 確認

1. デスクトップの「Kodi 起動」をダブルクリック（初回に信頼・実行の確認が出た場合は実行を選択）。方向キー、Enter、Escを確認。
2. Kodiの通常メニューから終了を一度試す。正常終了すれば日本語入力も復帰する。
3. 終了が止まった場合だけ Alt+Tab または Ctrl+Alt+D でデスクトップへ移り「Kodi 緊急終了」を押す。通常の終了要求、TERM、最後にKILLの順。強制終了時には未保存設定が失われる可能性あり。
4. Kodi使用中にキーだけ効かなくなった場合は「Kodi キーボード復旧」。復旧しなければ緊急終了後に「Kodi 起動」から起動する。

終了不良はまだ根本原因未確定。既に行ったウィンドウモード試験を繰り返さず、フリーズ時のスレッド待機状態・ログをHP内に残す。ログ原本・URLは公開しない。今回のアイコンは通常終了が失敗した場合の回復手段であり、根本修正済みとは扱わない。

結果は「アイコン作成できたか／キーが効いたか／普通に終了できたか」の3点だけ教えてください。

---

## 前回の作業50（記録。再実行不要）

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
