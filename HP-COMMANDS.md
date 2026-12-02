# HP コマンドボード

更新：2026-12-03 / 作業 09 — 本体の自動スリープを無効化

元の検証は停止せず、作業08で使った別のターミナルで実行します。元のターミナルに貼り付けないでください。

AC電源接続時の自動スリープだけを無効化します。画面の消灯時間、ロック設定、ネットワーク、DBは変更しません。管理者権限は使いません。

```bash
(
  set -e
  echo "=== 作業09 結果 ==="
  channel=xfce4-power-manager
  prop=/xfce4-power-manager/inactivity-on-ac
  version=$(dpkg-query -W -f='${Version}' xfce4-power-manager)
  echo "Xfce Power Manager: $version"
  printf '変更前: '
  xfconf-query -c "$channel" -p "$prop"
  case "$version" in
    4.18.*|1:4.18.*) never=14 ;;
    4.20.*|1:4.20.*) never=0 ;;
    *)
      echo "未確認のバージョンです。電源管理画面でシステムの自動スリープを「しない」に設定してください。"
      xfce4-power-manager-settings >/dev/null 2>&1 &
      exit 0 ;;
  esac
  xfconf-query -c "$channel" -p "$prop" -s "$never"
  actual=$(xfconf-query -c "$channel" -p "$prop")
  echo "変更後: $actual"
  test "$actual" = "$never"
  echo "AC電源時の自動スリープ無効値を保存しました。"
  echo "=== 画面の消灯設定（変更なし） ==="
  xfconf-query -c "$channel" -lv | grep -E 'blank-on-ac|dpms-on-ac'
  echo "=== 検証プロセス ==="
  ps -eo pid,stat,etime,wchan:24,comm,args | grep '[h]p_repeat.py run' || true
  echo "=== 作業09 完了 ==="
)
```

結果をフォームへ送信してください。元の検証はまだ停止しないでください。次の周回に進んだか確認してから、必要であれば再開方法を決めます。

Xfceのバージョンによって「しない」の内部値が異なります。4.18系では14、4.20系では0を使用します。設定値の保存だけでは実際に一晩スリープしないことはまだ証明できません。

## 運用ルール

公開可能な汎用コマンドのみ掲載します。認証情報、フォームURL、実配信URL、内部ネットワーク情報は掲載しません。
