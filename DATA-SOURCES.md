# 公開用の放送局・ブランドマスター

`data/stations.csv` には14か国101件の初期候補、 `data/brands.csv` には27件の調査用ブランド名を収録しています。優先度・照合用別名・IDはこのプロジェクト用に整理しました。 `tvg_ids` は照合用候補で、個々の配信URLや特定サービスでの掲載を確認した記録ではありません。

## 状態の読み方

- `identity_status=documented` は局名、提供主体、ブランドなどの同一性を根拠資料で確認したことを表します。 `proposed` は初期の候補です。
- `broadcast_status=documented` は資料が局の放送・番組提供を示したことを表します。資料の時点と範囲に依存します。 `unknown` は現行の放送・フィードの状況の確認が必要です。 `inactive` の局は新規自動照合と検証・通常のM3U出力から外れます。
- ブランド一覧は国や個別の編成を特定しません。例えば同じHBOブランドでも、日本・フィリピン・米国や異なる編成のフィードには別々のマスターIDを使います。地上波、ケーブル、衛星は局マスターの `kind` で区別します。
- いずれも日本からの視聴可否、加入の要否、インターネット配信権の根拠としては扱いません。

## 根拠資料

| 参照キー | 確認に使った情報 |
| --- | --- |
| `nhk` | 総合テレビとEテレの表記、地域別の番組表を持つこと。 [NHKの番組案内](https://www.event.nhk.or.jp/e-portal/detail.html?id=4646) · [NHK番組表APIの説明](https://api-portal.nhk.or.jp/) |
| `jba` | 日本の民放テレビ、地方局の放送エリア・系列・独立局。 [民放連の開局一覧](https://j-ba.or.jp/organization/jba101207.html) · [民放連の地上波と系列の解説](https://www.j-ba.or.jp/broadcasting/) |
| `gma` | GMAとGTVの別ブランド・フィリピンの地上波。 [GMA公式会社情報](https://www.gmanetwork.com/corporate/) |
| `ntc` | フィリピンのTV5およびPTVの放送事業者・放送局情報。 [フィリピンNTCの2025年9月資料](https://ntc.gov.ph/wp-content/uploads/2025/AUTHORIZED_BROADCAST_STATIONS/TV_List_September_2025.pdf) |
| `abs` | A2ZとALLTVの名称、ALLTVを運営するAMBS。 [ABS-CBNの公式発表](https://corporate.abs-cbn.com/newsroom/news-releases/2025/11/3/ambs-inks-licensing-agreement-with-abs-cbn-to-air-kapamilya-channel-on-alltv-starting-january-2?lang=en) |
| `abs-report` | フィリピンの専門局ブランド。 [ABS-CBNの年次資料](https://data-corporate.abs-cbn.com/wp-content/uploads/sites/3/2025/08/14155501/Annual-Report.pdf) |
| `net25` | NET25の名称とフィリピンの地上波事業。 [NET25会社案内](https://net25.com/aboutus) |
| `fcc` | 米国のWABC-TVのコールサインとニューヨークの地域性。 [FCCの局一覧](https://docs.fcc.gov/public/attachments/DA-26-541A1.pdf) |
| `acma` | オーストラリアの主要地上波ネットワークの区分。 [ACMAの放送区分資料](https://www.acma.gov.au/sites/default/files/2025-11/2025%20ACMA%20annual%20consumer%20survey%201%20-%20Broadcasting%2C%20Online%20content%20and%20News%20questionnaire.pdf) |
| `wbd` | HBOなどのブランド名。国別の現行ケーブル編成・契約は未確認。 [Warner Bros. Discoveryのブランド一覧](https://www.wbd.com/our-brands) |

公開用CSVに入れたのは、局・ブランドの名称と短い事実項目、本プロジェクトの分類、資料参照キーです。ロゴ、番組表、第三者の配信一覧やデータベースの複製、利用者情報、認証や契約上の非公開情報は収録していません。局名・ブランド名は識別のための表記です。ブランドの権利、第三者資料の再利用許諾、配信権はこのマスターによって付与されません。
