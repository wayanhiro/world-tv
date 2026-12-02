# HP コマンドボード

更新：2026-12-02 / 作業 05 — Mozcへの切り替え

作業04の結果を受信しました。Fcitx5は動作していますが、現在の入力方式は keyboard-jp（日本語配列の直接入力）です。

既に日本語変換が復旧している場合は実行不要です。復旧していない場合のみ、下のコードをコピーしてターミナルで実行してください。

```bash
(
  echo "=== 作業05 Mozc確認 ==="
  dpkg-query -W -f='${Status}\n' fcitx5-mozc 2>/dev/null || true
  if [ -r "$HOME/.config/fcitx5/profile" ]; then
    grep -E '^(Name|DefaultIM|Default Layout)=' "$HOME/.config/fcitx5/profile"
  fi
  fcitx5-remote -o
  fcitx5-remote -s mozc
  sleep 1
  printf 'State: '
  fcitx5-remote
  printf 'Input method: '
  fcitx5-remote -n
  echo "=== 作業05 完了 ==="
)
```

Firefoxのフォームの入力欄で日本語を試してください。変換できなければ、画面右下の入力アイコンで Mozc が選べるか確認します。実行結果と、日本語入力OKまたはNGをフォームで返してください。

設定の削除、追加インストール、OSの再起動は不要です。

## 運用ルール

公開可能な汎用コマンドのみ掲載します。フォームURLや認証情報、個人情報、実配信URL、実データは掲載しません。管理者権限やネットワーク設定は変更しません。
