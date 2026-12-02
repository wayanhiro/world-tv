# HP コマンドボード

最新版の作業手順をこの固定ページに掲載します。Firefox で再読み込みして、必要なコードブロックをコピーし、Linux のターミナルに Ctrl + Shift + V で貼り付けます。

## 現在の作業：照合結果の確認

以下は読み取り専用の確認です。配信先への接続は行いません。

```bash
cd ~/.local/share/worldtv/ops && ls -lh match
```

```bash
cd ~/.local/share/worldtv/ops && wc -l match/*.txt
```

```bash
cd ~/.local/share/worldtv/ops && head -n 10 match/候補ID_確認用.txt
```

## 次の作業：試験検証の準備

```bash
cd ~/.local/share/worldtv/WorldTV-1.2.0 && python3 -m worldtv preflight
```

実配信の検証は、配信元と利用条件を確認した少数の候補を選定してから行います。上記の確認コマンドだけで検証は始まりません。

## 運用ルール

- このページには公開可能な汎用コマンドのみを載せます。
- 個人情報、認証情報、一時転送コード、実データベース、実配信URL、非公開の調査データ、内部ネットワーク情報は掲載しません。
- 更新後は画面で内容を確認してから手動で実行します。自動実行や管理者権限の付与は行いません。
- 古い作業手順は最新版に置き換えます。エラーが出たら次のブロックに進みません。
