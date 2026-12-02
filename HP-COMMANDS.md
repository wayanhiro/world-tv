# HP コマンドボード

更新：2026-12-02 / 作業 01 — 試験検証の候補確認

Firefoxでこのページを再読み込みし、下のコードブロックを右上のコピーボタンでコピーしてください。HPのターミナルに Ctrl + Shift + V で貼り付けます。

## 今回の作業（この1ブロックだけ）

照合済みのファイルを読み、試験に使えそうな公共放送・公式ニュース系の候補を表示します。配信先には接続せず、データベースも変更しません。

```bash
cd ~/.local/share/worldtv/ops && python3 - <<'PY'
import csv
from collections import Counter
from urllib.parse import urlsplit
from pathlib import Path

def read(p):
    with open(p, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

coverage = read("match/HP照合_全A.csv")
matches = read("match/HP照合.csv")
local = {r["stream_id"]: r for r in read("local2.csv")}
ids = set(Path("match/候補ID_確認用.txt").read_text().split())
print("=== 照合結果 ===")
for status, count in Counter(r["HP照合結果"] for r in coverage).items():
    print(status, count)
print("検証候補ID数:", len(ids))
print("=== 試験候補 (まだ接続しない) ===")
targets = ("nhkworldjapan.jp", "france24.fr", "abcnewslive.us", "cbsnews247.us", "abcnews.au", "tvri.id")
seen = set()
counts = Counter()
for r in matches:
    sid = r["HP配信ID"]
    cid = r["公開局ID"].casefold()
    if cid not in targets or sid in seen or counts[cid] >= 3:
        continue
    if sid not in ids or r["照合結果"] != "局ID・フィード一致":
        continue
    row = local.get(sid, {})
    url = row.get("url") or row.get("stream_url") or ""
    try:
        host = urlsplit(url).hostname or "(不明)"
    except ValueError:
        host = "(不明)"
    print(sid, ascii(r["HP局名"]), ascii(host))
    flags = {k:v for k,v in row.items() if k in ("rights_status","contract_status","safety_status","status","latest_status")}
    if flags:
        print(" ", ascii(flags))
    seen.add(sid)
    counts[cid] += 1
print("=== 完了：配信検証は未開始 ===")
PY
```

表示された候補を確認してから、次回のページ更新で試験用IDと実行手順を案内します。候補の名前やホストだけでは利用条件を確定できません。

## 運用ルール

- 公開可能な汎用コマンドのみ掲載します。個人情報、認証情報、一時転送コード、実データベース、実配信URL、非公開の調査データ、内部ネットワーク情報は掲載しません。
- 更新内容を画面で確認してから手動で実行します。自動実行や管理者権限の付与は行いません。
- 古い作業手順は最新版に置き換えます。エラーが出たら次の処理に進みません。
