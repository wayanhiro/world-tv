# HP コマンドボード

更新：2026-12-02 / 作業 07 修正版 — 就寝中の自動検証（24時間モード）

## 寝る前にこの1ブロックを実行

先ほど実機試験を終えた最大12件のTVRI地域局を対象に、約2時間間隔で24時間モードの低頻度検証を行います。候補間は60秒空けます。同時検証は1件です。既存ツールの連続失敗による停止条件を維持します。

TVRIは公式の無料公開視聴サービスを提供しています。ただし第三者プレーヤー・定期的な技術検証について個別の利用条件は確定していません。今回は放送局自身の公開配信に限った暫定的な低頻度技術試験であり、権利確認済みとして登録するものではありません。既知の制限、認証、地域制限、DRMは回避しません。第三者中継先は対象外です。

専用有線LANの隔離が維持され、Wi-Fi・Bluetooth・VPNが無効で、Kodiと他の検証が停止している状態で実行してください。ターミナルは閉じず、PCの電源は入れたままにします。モニターを消しても構いません。

```bash
cd ~/.local/share/worldtv/WorldTV-1.2.0 &&
python3 -m worldtv preflight &&
python3 - <<'PY'
import csv
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from collections import Counter

app = Path.cwd()
ops = app.parent / "ops"
db = app / "tv.sqlite3"
if not db.is_file():
    sys.exit("作業DBがありません")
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
    sys.exit("対象候補なし。接続は開始しません。")
run = Path(tempfile.mkdtemp(prefix="night-", dir=ops))
idfile = run / "ids.txt"
idfile.write_text("".join(sid + "\n" for sid, name in selected), encoding="ascii")
(ops / "night-latest.txt").write_text(run.name + "\n", encoding="utf-8")
print("=== 作業07 夜間試験開始 ===", flush=True)
print("対象:", len(selected), "件 / 24時間モード / 2時間間隔", flush=True)
result = subprocess.run([
    "systemd-inhibit", "--what=sleep:idle", "--mode=block", "--who=WorldTV",
    sys.executable, str(ops / "hp_repeat.py"), "run",
    str(db), str(idfile), str(run / "results"),
    "--hours", "24", "--interval-min", "120", "--gap-seconds", "60", "--confirm-isolation"
])
print("=== 作業07 結果 ===", flush=True)
print("終了コード:", result.returncode)
p = run / "results/checks.csv"
if p.is_file():
    rows = read(p)
    print("検証記録数:", len(rows))
    if rows:
        print("結果内訳:", ascii(dict(Counter(r.get("status", r.get("result", "")) for r in rows))))
    subprocess.run([sys.executable, str(ops / "hp_repeat.py"), "report", str(p), str(run / "results/jst.csv")])
    report = run / "results/jst.csv"
    if report.is_file():
        print("日本時間帯別集計:")
        print(report.read_text(encoding="utf-8-sig"))
else:
    print("検証記録なし")
print("最終完了マーカー:", (run / "results/completed.txt").is_file())
print("=== 作業07 終了 ===", flush=True)
sys.exit(result.returncode)
PY
```

「周回 1 / 固定候補 12件」が表示されれば正常に開始しています。途中の確認操作は不要です。停止した場合も記録はローカルに残ります。スリープ抑止ロックの取得は前回成功していますが、Xfceの実際のアイドル時の挙動は未確認です。

24時間はツールが対応している最短運転時間です。翌朝まだ実行中でも、そのまま運転を続けて構いません。途中の結果は別のターミナルから下記の読み取り専用コマンドで回収できます。終了していれば「作業07 結果」から「作業07 終了」までをフォームに送ってください。実配信URL、認証情報、ログ原本、ネットワーク情報は送信しません。

## 翌朝の途中結果確認（今夜は実行不要）

```bash
python3 - <<'PY'
import csv
from pathlib import Path
from collections import Counter
ops = Path.home() / ".local/share/worldtv/ops"
name = (ops / "night-latest.txt").read_text().strip()
p = ops / name / "results/checks.csv"
print("=== 夜間試験 途中集計 ===")
if p.is_file():
    with p.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    print("記録数:", len(rows))
    print("結果内訳:", dict(Counter(r.get("status", r.get("result", "")) for r in rows)))
else:
    print("検証記録はまだありません")
print("完了:", (p.parent / "completed.txt").is_file())
print("=== 集計終了 ===")
PY
```

## 運用ルール

元のSQLiteは保持します。認証情報やフォームURLなどの非公開情報は掲載しません。ルーター設定・管理者権限は変更しません。公開M3Uの生成や利用条件の自動承認は行いません。
