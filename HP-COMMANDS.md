# HP コマンドボード

更新：2026-12-03 / 作業 08 — 夜間検証の停止原因確認

昨夜の検証は停止・再起動せず、別のターミナルから状態を調べます。既存の検証結果とDBは変更しません。

## 今回の操作

FirefoxでF5を押し、下のコードをコピーします。Ctrl + Alt + T で新しいターミナルを開き、Ctrl + Shift + V で貼り付けて実行します。元のターミナルには貼り付けないでください。

```bash
(
echo "=== 作業08 結果 ==="
date '+%Y-%m-%d %H:%M:%S %Z'
echo "=== 検証プロセス ==="
ps -eo pid,ppid,stat,etime,time,comm,args | grep -E '[h]p_repeat.py run|[s]ystemd-inhibit.*WorldTV' || true
echo "=== スリープ抑止 ==="
systemd-inhibit --list --no-pager
echo "=== 昨夜からの電源管理イベント ==="
journalctl -b --since 'yesterday 22:50' --no-pager -o short-iso -u systemd-suspend.service -u systemd-hibernate.service -u systemd-logind.service 2>/dev/null | grep -Ei 'suspend|sleep|resum|hibernat|wake|inhibit' | tail -n 35
echo "=== カーネルのスリープ記録 ==="
journalctl -b -k --since 'yesterday 22:50' --no-pager -o short-iso 2>/dev/null | grep -Ei 'PM: suspend|PM: resume|hibernat|ACPI:.*waking' | tail -n 20
echo "=== Xfce 電源設定 ==="
xfconf-query -c xfce4-power-manager -lv 2>/dev/null
echo "=== 夜間試験の保存済み結果 ==="
python3 - <<'PY'
import csv
from pathlib import Path
from collections import Counter
ops = Path.home() / ".local/share/worldtv/ops"
name = (ops / "night-latest.txt").read_text().strip()
p = ops / name / "results/checks.csv"
if p.is_file():
    with p.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    print("記録数:", len(rows))
    print("結果内訳:", dict(Counter(r.get("status", r.get("result", "")) for r in rows)))
    if rows:
        for key in rows[0]:
            if any(x in key.lower() for x in ("time", "date", "round", "cycle", "stamp")):
                print(key, "first:", rows[0].get(key), "last:", rows[-1].get(key))
else:
    print("記録なし")
print("完了マーカー:", (p.parent / "completed.txt").is_file())
PY
echo "=== 作業08 完了 ==="
)
```

「作業08 結果」から「作業08 完了」までをGoogleフォームに送信してください。元の検証は中断せず、ネットワークや権限も変更しません。

スリープ記録が取得できない場合は、それだけでスリープがなかったとは判断しません。電源管理の設定、プロセス状態、記録時刻と合わせて判断します。

## 運用ルール

公開可能な汎用コマンドだけ掲載します。認証情報、フォームURL、実配信URL、実データベース、内部ネットワーク情報は掲載しません。
