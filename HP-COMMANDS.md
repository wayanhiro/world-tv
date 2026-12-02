# HP コマンドボード

更新：2026-12-02 / 作業 02 — 新版での初回配信試験

FirefoxでF5を押し、下のコードブロックをコピーして、HPのターミナルへ Ctrl + Shift + V で貼り付けます。

## 今回の作業（1ブロック）

照合済み候補から、France 24 と TVRI の放送局ドメインに一致する候補を最大3件だけ短時間試験します。公開配信ページは確認済みですが、個々の配信の第三者プレーヤー利用条件は未確定です。今回は通常の公開配信への単発の技術確認に限定し、認証・地域制限・DRMの回避はしません。定期検証やM3U公開、権利確認済みへの変更は行いません。

専用有線LANの隔離が維持され、Wi-Fi・Bluetooth・VPNが無効で、Kodiと他の検証が停止していることを確認してから実行してください。

```bash
cd ~/.local/share/worldtv/WorldTV-1.2.0 && python3 -m worldtv preflight && python3 - <<'PY'
import csv
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

ops = Path("../ops")
def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

local = {r["stream_id"]: r for r in read(ops / "local2.csv")}
ids = set((ops / "match/候補ID_確認用.txt").read_text().split())
targets = {
    ("france24.fr", "live.france24.com"): 1,
    ("tvri.id", "ott-balancer.tvri.go.id"): 2,
}
selected = []
seen = set()
for m in read(ops / "match/HP照合.csv"):
    sid = m["HP配信ID"]
    if not sid.isdecimal() or sid in seen or sid not in ids or m["照合結果"] != "局ID・フィード一致":
        continue
    r = local.get(sid, {})
    name = m["HP局名"]
    try:
        url = urlsplit(r.get("url") or r.get("stream_url") or "")
        key = (m["公開局ID"].casefold(), url.hostname)
    except ValueError:
        continue
    if key not in targets or targets[key] <= 0:
        continue
    if url.scheme not in ("http", "https") or url.username is not None or url.password is not None:
        continue
    if "geo-blocked" in name.casefold():
        continue
    if r.get("rights_status") not in ("unreviewed", "confirmed") or r.get("contract_status") not in ("unreviewed", "public"):
        continue
    if r.get("safety_status") not in ("unreviewed", "reviewed"):
        continue
    selected.append((sid, name))
    seen.add(sid)
    targets[key] -= 1

if not selected:
    sys.exit("対象なし。検証を開始しません。")
print("=== 新版の短時間試験 ===", flush=True)
for sid, name in selected:
    print(sid, ascii(name), flush=True)
for i, (sid, name) in enumerate(selected):
    if i:
        time.sleep(10)
    print("=== 試験", i + 1, "/", len(selected), "ID", sid, "===", flush=True)
    result = subprocess.run([sys.executable, "-m", "worldtv", "--db", "tv.sqlite3", "probe", "--retry", "--stream-id", sid, "--limit", "1", "--confirm-isolation"])
    if result.returncode:
        sys.exit("コマンド異常終了。ここで停止します。")
subprocess.run([sys.executable, "-m", "worldtv", "--db", "tv.sqlite3", "status"], check=True)
print("=== 試験終了：定期検証はまだ開始していません ===", flush=True)
PY
```

最後の試験結果と status の集計を確認してください。失敗した候補も削除しません。地域制限やアクセス拒否があれば迂回しません。結果送信用フォームが完成したら、必要な出力だけを貼り付けて送信します。

公式の公開視聴案内：
- https://howtowatch.france24.com/en/country/japan/
- https://klik.tvri.go.id/

## 運用ルール

- 公開可能な汎用コマンドのみ掲載します。個人情報、認証情報、一時転送コード、実データベース、実配信URL、非公開の調査データ、内部ネットワーク情報は掲載しません。
- 更新内容を確認してから手動で実行します。自動実行や管理者権限の付与は行いません。
- 元DBは変更せず、移行済みの作業用コピーのみを使用します。
- エラーが出たら次の処理に進みません。
