# HP コマンドボード

更新：2026-12-03 / 作業 11 — 外出中の稼働記録

元の配信検証は止めず、そのまま継続します。今回のコマンドは別のターミナルで実行します。追加の配信接続、DB変更、電源設定変更はありません。

## 外出前にこの1ブロックだけ実行

```bash
cd ~/.local/share/worldtv/ops &&
python3 -u - <<'PY'
import csv
import time
import subprocess
from pathlib import Path
from datetime import datetime
from collections import Counter

ops = Path.cwd()
name = (ops / "night-latest.txt").read_text().strip()
p = ops / name / "results/checks.csv"
log = ops / "outing-monitor.csv"
value = subprocess.check_output(["xfconf-query", "-c", "xfce4-power-manager", "-p", "/xfce4-power-manager/inactivity-on-ac"], text=True).strip()
print("AC inactivity setting:", value)
if value != "14":
    raise SystemExit("電源設定が想定と異なります。確認してください。")
def suspend_seconds():
    return time.clock_gettime(time.CLOCK_BOOTTIME) - time.monotonic()
baseline = suspend_seconds()
start = time.clock_gettime(time.CLOCK_BOOTTIME)
with log.open("a", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["time", "additional_suspend_seconds", "records", "rounds", "success", "timeout", "completed"])
    print("=== 作業11 稼働記録開始 ===")
    while True:
        try:
            rows = []
            if p.is_file():
                with p.open(encoding="utf-8-sig", newline="") as source:
                    rows = list(csv.DictReader(source))
            count = Counter(r.get("status") for r in rows)
            rounds = len({r.get("round") for r in rows if r.get("round")})
            done = (p.parent / "completed.txt").is_file()
            values = [datetime.now().isoformat(timespec="seconds"), round(max(0, suspend_seconds()-baseline)), len(rows), rounds, count["success"], count["timeout"], done]
            w.writerow(values)
            f.flush()
            print(*values, sep=" | ")
            if done or time.clock_gettime(time.CLOCK_BOOTTIME)-start >= 86400:
                break
        except OSError as e:
            print("記録エラー:", type(e).__name__)
        time.sleep(300)
print("=== 作業11 終了 ===")
PY
```

「作業11 稼働記録開始」と集計1行が表示されたら操作不要です。両方のターミナルを閉じず、PC本体の電源を入れたままにします。モニターは消して構いません。

この記録プログラムは5分ごとに既存の検証結果と追加のサスペンド時間をローカルCSVに記録します。24時間経過または検証完了時に終了します。スリープが発生すれば復帰時にその時間を記録します。追加のネット通信はしません。

帰宅後、結果をフォームで送るか、次の集計コマンドを実行します。

## 運用ルール

フォームURL、認証情報、実配信URL、内部ネットワーク情報、実DBは公開しません。既存の検証を並行起動しません。
