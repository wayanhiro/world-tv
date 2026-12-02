# HP コマンドボード

更新：2026-12-02 / 作業 06 — 複数局の実配信検証と定期検証ツールの実機試験

日本語入力は復旧済みです。前の作業はやり直しません。

## 実行するのはこの1ブロックだけ

照合済み候補からTVRIの公式配信ドメインの地域局を最大12件選び、既存の定期検証ツールで1周だけ短時間検証します。結果は作業用DBに保存します。長時間の自動検証を始める前に、このツール自体の実配信での動作を確認します。

TVRIの公式視聴サービスは https://klik.tvri.go.id/ です。個別配信の自動検証や第三者プレーヤーに関する条件は未確定です。利用条件に反することが分かっている候補、認証付き配信、地域制限付きの候補は対象にしません。権利確認済みへの変更やM3Uの公開は行いません。

専用有線LANの隔離が維持され、Wi-Fi・Bluetooth・VPNが無効で、Kodiと他の検証が停止していることを確認してから実行します。

```bash
cd ~/.local/share/worldtv/WorldTV-1.2.0 &&
python3 -m worldtv preflight &&
python3 - <<'PY'
import csv
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter

app = Path.cwd()
ops = app.parent / "ops"
db = app / "tv.sqlite3"
if not db.is_file():
    sys.exit("作業DBが見つかりません")
def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))
ids = set((ops / "match/候補ID_確認用.txt").read_text().split())
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp) / "fresh.csv"
    subprocess.run([sys.executable, "-m", "worldtv", "--db", str(db), "export-csv", str(p)], check=True)
    local = {r["stream_id"]: r for r in read(p) if r["stream_id"] in ids}
selected = []
seen = set()
for m in read(ops / "match/HP照合.csv"):
    sid = m["HP配信ID"]
    name = m["HP局名"]
    if not sid.isdecimal() or sid in seen or sid not in ids or m["照合結果"] != "局ID・フィード一致":
        continue
    if m["公開局ID"].casefold() != "tvri.id":
        continue
    row = local.get(sid, {})
    try:
        u = urlsplit(row.get("url") or row.get("stream_url") or "")
    except ValueError:
        continue
    if u.hostname != "ott-balancer.tvri.go.id" or u.scheme not in ("http", "https"):
        continue
    if u.username is not None or u.password is not None or u.query or u.fragment:
        continue
    if any(x in name.casefold() for x in ("geo-blocked", "geoblocked", "national", "nasional", "sport", "subscription")):
        continue
    if row.get("rights_status") not in ("unreviewed", "confirmed") or row.get("contract_status") not in ("unreviewed", "public"):
        continue
    if row.get("safety_status") not in ("unreviewed", "reviewed"):
        continue
    selected.append((sid, name))
    seen.add(sid)
    if len(selected) >= 12:
        break

if not selected:
    sys.exit("対象候補なし。ネット接続は開始しません。")
run = Path(tempfile.mkdtemp(prefix="pilot-", dir=ops))
idfile = run / "ids.txt"
idfile.write_text("".join(sid + "\n" for sid, name in selected), encoding="ascii")
print("=== 作業06 開始 ===", flush=True)
print("対象:", len(selected), "件", flush=True)
for sid, name in selected:
    print(sid, ascii(name), flush=True)
start = time.monotonic()
result = subprocess.run([
    "systemd-inhibit", "--what=sleep:idle", "--mode=block", "--who=WorldTV",
    sys.executable, str(ops / "hp_repeat.py"), "run",
    str(db), str(idfile), str(run / "results"),
    "--once", "--gap-seconds", "30", "--confirm-isolation"
])
print("=== 作業06 結果 ===", flush=True)
print("終了コード:", result.returncode)
print("対象数:", len(selected))
print("所要時間（秒）:", round(time.monotonic() - start))
p = run / "results/checks.csv"
if p.is_file():
    rows = read(p)
    print("記録数:", len(rows))
    for key in ("status", "result", "check_status", "latest_status"):
        if rows and key in rows[0]:
            print("検証結果内訳:", ascii(dict(Counter(r.get(key, "") for r in rows))))
            break
else:
    print("checks.csv 未生成")
subprocess.run([sys.executable, "-m", "worldtv", "--db", str(db), "status"], check=True)
print("=== 作業06 完了 ===", flush=True)
sys.exit(result.returncode)
PY
```

終了後は「作業06 結果」から「作業06 完了」までをフォームに貼り付けてください。途中で止まった場合は最後のエラーを送ってください。実配信URL、認証情報、ログ原本は送信不要です。

## 次の段階

結果をもとに、利用条件を確認できた配信元を選び、24時間以上の定期検証へ移ります。第三者中継先や契約条件が不明な候補も視聴希望からは削除しません。既知の利用制限・地域制限・DRMは回避しません。

## 運用ルール

公開可能な汎用コマンドだけを掲載します。フォームURL、認証情報、個人情報、実データベース、実配信URL、内部ネットワーク情報は掲載しません。管理者権限やルーター設定を変更しません。元のSQLiteは保持します。
