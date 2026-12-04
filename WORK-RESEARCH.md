# 重要更新：2026-12-04 固定226枠回収済み

正式な希望局一覧： [work-research-priority-226.csv](./work-research-priority-226.csv)

Googleフォームの2026/12/04 16:58:49の回答から順位1〜226を欠落・重複なしで回収した。rank / representative_country / name の3列。HPから再取得する必要はない。旧64枠CSVは過去の参考資料であり、こちらを優先する。局名リストは視聴成功リストではないため実測結果と照合する。必要な追加情報は利用可能な記録から取得し、HPへの追加操作は実再生検証など本当に必要な場合に限る。

以下の226枠抽出手順は履歴として残すが、実行不要。

---

# World TV — 放送局探索班への引き継ぎ / 2026-12-04

このページは作業56（Kodi修理）とは独立。HP-COMMANDS.mdは変更しない。

## HPから希望226枠の一覧を取り出す

Kodiの設定・DBは変更しない。既存の作業15、38、39のCSVから局名と照合結果だけを集計。配信URL、アカウント情報、ログ原文は出力しない。下の結果をGoogleフォームに送るか、保存されたCSVをWorkに添付する。

~~~bash
python3 - <<'PY'
import csv
from pathlib import Path
from collections import defaultdict
D=Path.home()/"Desktop/World TV"
O=Path.home()/".local/share/worldtv/ops"
def read(p):
    with p.open(encoding="utf-8-sig",newline="") as f:
        return list(csv.DictReader(f))
w=read(D/"15 Priority shortlist.csv")
if len(w)!=226 or len({r["rank"] for r in w})!=226:
    raise SystemExit("希望226枠が一致しません")
a=read(D/"15 Exact HP alternatives.csv")
s=Path((O/"selection38-latest.txt").read_text().strip())
m=read(s/"226 Kodi name matches.csv")
p=read(s/"Priority 39.csv")
exact={r["rank"]:int(r["possible_matches"]) for r in m}
aliases=defaultdict(set)
for r in p:
    aliases[r["rank"]].add(r["Kodi name"])
alts=defaultdict(int)
for r in a:
    alts[r["rank"]]+=1
def cell(x):
    x=" ".join(str(x or "").split())
    return "'"+x if x.startswith(("=","+","-","@")) else x
head=["rank","wanted","country","exact matches at work38","alias names at work39","original alternative count","status"]
rows=[]
for r in w:
    k=r["rank"]
    rows.append([k,r["name"],r.get("representative_country",""),exact.get(k,"unknown"),len(aliases[k]),alts[k],"no name match" if not aliases[k] and exact.get(k)==0 else "candidate / playback not established"])
out=D/"Work research 226.csv"
with out.open("w",encoding="utf-8",newline="") as f:
    wr=csv.writer(f);wr.writerow(head);wr.writerows([[cell(x) if isinstance(x,str) else x for x in row] for row in rows])
print("=== Work research 226 ===")
print("作業38/39時点の照合。現在の再生可否ではありません。")
print("rank | country | wanted | exact | aliases | alternatives")
for k,n,c,e,b,a,st in rows:
    print(" | ".join(map(str,[k,cell(c),cell(n),e,b,a])))
print("候補名ゼロ:",sum(r[-1]=="no name match" for r in rows))
print("保存先:",out)
PY
~~~

## Workへの指示

目的：固定希望226枠から、既存登録のない局・視聴できていない局の公開かつ正規の配信先を個別探索して、Kodiで試聴できる候補を増やす。単なる索引の再検証や公式サイトの一覧では完了ではない。

参照：
- Google Sheets World TV HP Results: https://docs.google.com/spreadsheets/d/1iTUMiSKEet23gujwrwKtCHy1XfvG3T7Ffa8fdgBEeNQ/edit
- GitHub https://github.com/wayanhiro/world-tv
- 作業50のコード hp-external50.py、作業38/39の照合、作業47の実再生、作業48のお気に入り
- HPから共有する Work research 226.csv（局名・照合情報のみ）

先行着手：CBS、PBS、The CW、NHK総合、テレビ朝日、テレビ東京、フジテレビ、日本テレビ、5、BBC News、BBC Scotland、Channel 4、S4C、ABC News Australia（既にKodi実再生成功なので重複候補ではなく現状確認）、Nine、CBC Television、CTV、ICI Radio-Canada Télé。フィリピンGMA/GTV/TV5/A2Z/PTV/NET25、インドネシアRCTI/SCTV/Indosiar/Trans TV/TVRIも優先。後から226枠で優先度を照合する。候補ゼロという記録は12月3日時点の名前照合であり、未登録確定ではない。

要件：
1. 局名、別名、地域局、系列、国・フィードを同定。ニュース専用の派生配信を本放送と混同しない。
2. 公開索引7種類だけに依存せず、放送局の公式配信ページ、正規の無料サービス、公開技術資料、公開プレイリストから配信元を探す。合法的に公開された配信候補を調査する。地域制限、DRM、認証、加入要件は回避しない。
3. 実際に使える公開HLS等の直接再生候補を、利用条件・配信元根拠・確認日・提供地域と一緒に整理。公式ブラウザ視聴のみ、要契約、配信元不明、見つからない、は別分類。HTTP200だけで成功としない。Workからの接続と日本HPでの再生は別。
4. 作業50で得た2662新規URLのうち1709件がsource review、580件がURL/access review、39件がeligible。HP上の非公開CSVと照合し、必要に応じて配信元根拠の追加を提案。既存のURLを再検証することだけを成果にしない。
5. 成果物は不足局台帳CSV、新規直接再生候補CSV、公式サイト専用候補CSV、HPの既存ガード付き検証機能に渡せる候補ファイル。成功分を独立M3Uおよび個別STRMとして追加する処理まで作る。現行PVR、M3U、EPG、お気に入り、DBを上書きしない。Kodi Videos > Files > 33 Direct test 配下で試聴できる構成にする。
6. GitHubの公開リポジトリにはコードと公開資料の参照のみ。私用の配信URL一覧、トークン、署名付きURL、SQLite、ログを載せない。HP実測は既存隔離LANと検証ガードを維持。通常チャットがHP-COMMANDS.mdでKodi修理中なので上書きしない。
7. 第一便の候補がまとまったらその時点で使える成果物として渡す。全件調査完了を待たず、国別・局別のまとまりでKodi試聴を増やす。追加URL数ではなく新規の実視聴可能局数を成果とする。
