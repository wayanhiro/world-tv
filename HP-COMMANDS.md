# HP コマンドボード

更新：2026-12-02 / 作業 03 — 本番候補の集計と自動検証の準備

FirefoxでF5を押し、下のコードブロックをコピーして、HPのターミナルに Ctrl + Shift + V で貼り付けます。

## 今回の作業（1ブロック）

既存の試験結果を保ったまま、視聴希望候補の国別件数、配信元別件数、利用条件の確認状況をまとめます。定期検証用ツールとスリープ抑止機能も確認します。個別の配信先への新規接続は行いません。

```bash
cd ~/.local/share/worldtv/WorldTV-1.2.0 && python3 - <<'PY'
import csv
import sys
import subprocess
import tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ops = Path("../ops")
ids = set((ops / "match/候補ID_確認用.txt").read_text().split())
def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

with tempfile.TemporaryDirectory() as tmp:
    csvpath = Path(tmp) / "fresh.csv"
    subprocess.run([sys.executable, "-m", "worldtv", "--db", "tv.sqlite3", "export-csv", str(csvpath)], check=True)
    selected = {r["stream_id"]: r for r in read(csvpath) if r["stream_id"] in ids}

print("=== 作業03 結果 ===")
print("照合済み候補:", len(ids), "現在のDBで確認:", len(selected))
countries = Counter()
hosts = Counter()
review = Counter()
eligible = []
for r in read(ops / "match/HP照合.csv"):
    sid = r["HP配信ID"]
    if sid in selected and r["照合結果"] == "局ID・フィード一致":
        countries[r["国"] or "不明"] += 1
for sid, row in selected.items():
    rights = row.get("rights_status", "unknown")
    contract = row.get("contract_status", "unknown")
    safety = row.get("safety_status", "unknown")
    review[(rights, contract, safety)] += 1
    try:
        host = urlsplit(row.get("url") or row.get("stream_url") or "").hostname or "(不明)"
    except ValueError:
        host = "(不明)"
    hosts[host] += 1
    if rights == "confirmed" and contract == "public" and safety == "reviewed":
        eligible.append(sid)
print("国別候補数:", ascii(dict(countries.most_common(15))))
print("配信元上位30:")
for host, n in hosts.most_common(30):
    print(ascii(host), n)
print("権利 / 契約 / 安全性:")
for states, n in review.most_common():
    print(ascii(states), n)
print("3条件確認済み:", len(eligible))
print("全候補を1回検証する上限目安（35秒＋10秒間隔）:", round(len(selected)*45/3600, 1), "時間")
print("25候補の1周上限目安:", round(25*45/60, 1), "分")
p = subprocess.run([sys.executable, str(ops / "hp_repeat.py"), "run", "--help"], capture_output=True, text=True)
print("定期検証ツール:", "OK" if p.returncode == 0 else "NG")
p = subprocess.run(["systemd-inhibit", "--what=sleep:idle", "--mode=block", "--who=WorldTV", "true"], capture_output=True, text=True)
print("スリープ抑止の取得:", "OK" if p.returncode == 0 else "NG")
print("=== 作業03 完了 ===")
PY
```

結果送信用フォームが完成したら「作業03 結果」から「作業03 完了」までを貼り付けて送信してください。URL全文や認証情報、ログ原本は送信しません。

定期検証は利用条件を確認した対象を選び、少数ずつ開始します。上記の抑止テストはロックの取得可否だけを確認し、Xfceの実際のアイドル動作は別途確認します。

## 運用ルール

- 公開可能な汎用コマンドのみ掲載します。個人情報、認証情報、一時転送コード、実データベース、実配信URL、非公開の調査データ、内部ネットワーク情報は掲載しません。
- 更新内容を確認してから手動で実行します。管理者権限やルーター設定は変更しません。
- 元DBを保持し、移行済みの作業用コピーを利用します。
- 既知の利用制限や地域制限、DRMは回避しません。
