# HP コマンドボード

更新：2026-12-03 / 作業 12 — 対象拡大・次の一括検証準備

現在の12局の定期試験は、スリープ対策後に正常な周回を確認できました。24時間終了を待つ必要はありません。ここからは新しい局を増やす作業に切り替えます。

## A. 今の試験を動かしたまま、次の候補を準備する

FirefoxでF5を押し、下のコードをコピーします。Ctrl + Alt + T で新しいターミナルを開き、貼り付けて実行してください。元の2つのターミナルはまだ止めなくて構いません。

この処理は既存CSVの読み取りとローカル候補表の作成のみです。ネット接続、DBの書き換え、権利状態の変更はありません。

```bash
cd ~/.local/share/worldtv/ops &&
python3 - <<'PY'
import csv
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlsplit

ops = Path.cwd()
def read(p):
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))

ids = set((ops / "match/候補ID_確認用.txt").read_text().split())
local = {r["stream_id"]: r for r in read(ops / "local2.csv") if r["stream_id"] in ids}
seen = set()
groups = defaultdict(list)
review = []
excluded = Counter()
for m in read(ops / "match/HP照合.csv"):
    sid = m["HP配信ID"]
    if sid in seen or sid not in local or m["照合結果"] != "局ID・フィード一致":
        continue
    seen.add(sid)
    r = local[sid]
    name = m["HP局名"]
    n = name.casefold()
    country = m["国"]
    try:
        u = urlsplit(r.get("url") or r.get("stream_url") or "")
        h = u.hostname or ""
        port = u.port
    except ValueError:
        excluded["invalid URL"] += 1
        continue
    if not h or u.scheme not in ("http", "https") or port not in (None,80,443) or u.username is not None or u.password is not None:
        excluded["unsupported connection"] += 1
        continue
    if any(x in n for x in ("geo-blocked","geoblocked","geo blocked","subscription","pay-per-view","drm")):
        excluded["restriction marker"] += 1
        continue
    if r.get("rights_status") not in ("unreviewed","confirmed") or r.get("contract_status") not in ("unreviewed","public") or r.get("safety_status") not in ("unreviewed","reviewed"):
        excluded["review status"] += 1
        continue
    # These are candidates for source review, not approved streams.
    group = ""
    if h == "ott-balancer.tvri.go.id" and country == "ID" and n.startswith("tvri "):
        if not any(x in n for x in ("sport","national","nasional")):
            group = "TVRI regional"
    elif h == "live.france24.com" and "france 24" in n:
        group = "France 24"
    elif h == "abc-news-dmd-streams-1.akamaized.net" and country == "AU" and "abc news" in n:
        group = "ABC News AU"
    elif h in ("rtvelivestream.rtve.es","ztnr.rtve.es") and country == "ES" and n.startswith("24 horas"):
        group = "RTVE 24 Horas"
    elif h in ("bloomberg.com","www.bloomberg.com") and n.startswith("bloomberg tv"):
        group = "Bloomberg TV"
    if group:
        groups[group].append((sid,country,name,h))
    else:
        review.append((country,h,name,sid))
p = ops / "next-source-review.csv"
with p.open("w",encoding="utf-8",newline="") as f:
    w = csv.writer(f)
    w.writerow(["group","stream_id","country","station","host","review_state"])
    for g, rows in groups.items():
        for sid,country,name,h in rows:
            w.writerow([g,sid,country,name,h,"source_review_required"])
    for country,h,name,sid in review:
        w.writerow(["other",sid,country,name,h,"source_review_required"])
print("=== 作業12 結果 ===")
print("配信元の照合候補:")
for g,rows in groups.items():
    print(g, len(rows))
    for sid,country,name,h in rows:
        print(" ",sid,ascii(name),ascii(h))
print("上記の合計:",sum(map(len,groups.values())))
print("その他の要調査候補:",len(review))
print("今回対象外（候補は元データに保持）:",dict(excluded))
print("候補表をローカルに保存しました。")
print("=== 作業12 完了 ===")
PY
```

結果をフォームへ送ってください。公開視聴ページと候補の配信元を照合するための資料です。利用条件未確認の候補は承認済みと扱いません。

公式視聴案内の確認先：
- TVRI: https://klik.tvri.go.id/
- France 24: https://howtowatch.france24.com/en/country/japan/
- ABC News: https://help.abc.net.au/hc/en-us/articles/13845760226831-How-can-I-access-ABC-services-overseas
- RTVE: https://www.rtve.es/play/24-horas/
- Bloomberg: https://www.bloomberg.com/tv

## B. 次の実配信試験へ切り替えるとき

Aは実行中の検証に干渉しません。新規検証を開始する前に、元の配信検証を周回間の待機中に Ctrl + C で終了させ、プロンプトが戻ったことを確認します。記録専用のターミナルも Ctrl + C で終了できます。結果のCSVとDBは保持します。

Aの結果を確認したうえで、次回のコードは複数配信元を順に検証するものに更新します。同じDBへの検証の並行起動は行いません。

## 運用ルール

公開可能な汎用コマンドのみ掲載します。フォームURL、認証情報、実データ、配信URL全文、内部ネットワーク情報は公開しません。既知の利用制限や地域制限、DRMは回避しません。
