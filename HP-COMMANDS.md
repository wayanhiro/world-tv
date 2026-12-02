# HP コマンドボード

更新：2026-12-03 / 作業 10 — 夜間検証の途中集計と次の対象局の選定

AC電源接続時の自動スリープ無効化は設定済みです。現在の夜間検証はそのまま動かし、別のターミナルで次の調査を進めます。新規の配信接続、DBの変更、電源設定の変更はありません。

FirefoxでF5を押し、下のコードをコピーして、作業09で使用した別のターミナルに貼り付けます。

```bash
cd ~/.local/share/worldtv/WorldTV-1.2.0 && python3 - <<'PY'
import csv
import time
from pathlib import Path
from collections import Counter, defaultdict
from urllib.parse import urlsplit

ops = Path("../ops")
def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

print("=== 作業10 結果 ===")
if hasattr(time, "CLOCK_BOOTTIME"):
    suspended = time.clock_gettime(time.CLOCK_BOOTTIME) - time.monotonic()
    print("OS起動以降の累積サスペンド時間（分）:", round(suspended / 60, 1))
name = (ops / "night-latest.txt").read_text().strip()
p = ops / name / "results/checks.csv"
if p.is_file():
    rows = read(p)
    print("夜間検証記録数:", len(rows))
    print("周回別件数:", dict(Counter(r.get("round", "?") for r in rows)))
    print("成功・失敗:", dict(Counter(r.get("status", "?") for r in rows)))
else:
    print("夜間検証記録なし")
print("完了:", (p.parent / "completed.txt").is_file())

ids = set((ops / "match/候補ID_確認用.txt").read_text().split())
local = {r["stream_id"]: r for r in read(ops / "local2.csv") if r["stream_id"] in ids}
groups = defaultdict(list)
seen = set()
for m in read(ops / "match/HP照合.csv"):
    sid = m["HP配信ID"]
    if sid in seen or sid not in local or m["照合結果"] != "局ID・フィード一致":
        continue
    seen.add(sid)
    country = m["国"]
    r = local[sid]
    try:
        host = urlsplit(r.get("url") or r.get("stream_url") or "").hostname or "(不明)"
    except ValueError:
        host = "(不明)"
    groups[country].append((host, m["HP局名"]))
print("=== 主要国の配信元一覧（利用条件調査用） ===")
for country in ("JP", "PH", "ID", "US", "GB", "AU", "CA", "FR", "IT", "ES"):
    group = groups.get(country, [])
    counts = Counter(h for h, n in group)
    print(country, "候補数:", len(group), "配信元数:", len(counts))
    for host, n in counts.most_common(8):
        names = list(dict.fromkeys(name for h, name in group if h == host))[:3]
        print(" ", ascii(host), n, ascii(names))
print("=== 作業10 完了 ===")
PY
```

作業10の結果をフォームに送ってください。配信元の名前と局名は利用条件調査の候補であり、公式または利用許諾済みと自動認定するものではありません。累積サスペンド時間はOS起動以降の総計で、昨夜だけの時間ではありません。

元の検証ターミナルはそのままにしてください。新しい検証は並行して開始しません。

## 運用ルール

公開可能な汎用コマンドのみ掲載します。フォームURL、認証情報、実配信URL、内部ネットワーク情報、実データベースは掲載しません。
