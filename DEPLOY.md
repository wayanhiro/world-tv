# GitHub配布と更新

## 配布元を準備する

1. 専用の空リポジトリを用意します。既存の私用リポジトリをforkしたり、履歴を移したりせず、審査済みの公開用ファイルだけで最初のコミットを作ります。コミット名とメール、公開プロフィールへの意図しないリンクを公開レビューで確認します。
2. MSI側で `py tools/build_release.py release-out` を実行すると、 `public-files.txt` に列挙したファイルだけからZIP、ブートストラップ、両者のSHA-256一覧が生成されます。公開前に内容とGitのステージを照合します。DB、実機プロファイル、取り込んだM3U、生成済みM3U・CSV、ログ、トークン、作業フォルダーは持ち込みません。
3. 明示的な承認を得たあとに公開します。タグ `v1.2.0` のReleaseを用意し、 `WorldTV-1.2.0.zip`、 `WorldTV-1.2.0.sha256`、 `install_release.py` を添付します。以降も版別タグから取得します。アップロードは開発側で行います。 [GitHub Releasesの管理](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository)
4. 端末の操作者に開発側で確認済みのSHA-256を信頼できる別経路で伝えます。初回はブートストラップとZIP両方のハッシュが必要です。例えばMSI上の承認済み配布物から表示した値を、操作者が手元の端末で照合します。同じReleaseから取得したハッシュは誤配布・破損の検出には使えますが、そのRelease自体を信頼する独立根拠にはなりません。

## 専用Linux端末で取得・検証・展開

リリースURLの `OWNER/REPOSITORY` を承認済みの公開先に置き換え、 `INSTALLER_SHA` と `ZIP_SHA` を別経路で受け取った64桁の値で設定します。認証情報は不要です。 [版別リリースへのリンク](https://docs.github.com/en/repositories/releasing-projects-on-github/linking-to-releases)

```bash
REL='https://github.com/OWNER/REPOSITORY/releases/download/v1.2.0'
INSTALLER_SHA='<信頼済みのinstall_release.pyのSHA-256>'
ZIP_SHA='<信頼済みのZIPのSHA-256>'
STAGE=$(mktemp -d) && cd "$STAGE"
curl --proto '=https' --proto-redir '=https' --max-time 90 -fLSsO "$REL/install_release.py" &&
curl --proto '=https' --proto-redir '=https' --max-time 90 -fLSsO "$REL/WorldTV-1.2.0.zip" &&
printf '%s  %s\n' "$INSTALLER_SHA" install_release.py | sha256sum --strict -c - &&
python3 install_release.py WorldTV-1.2.0.zip "$ZIP_SHA"
```

一般ユーザーで実行します。ブートストラップはZIPのハッシュとパスを検査し、新しいバージョン専用ディレクトリに展開します。失敗時は旧版とデータを保持します。次回は以前に検証済みの版の `tools/install_release.py` を使えるため、ZIPだけをダウンロードできます。

## 既存データの移行とロールバック

1. 旧版の検証を止めます。既存のSQLiteの絶対パスを `DB` に設定し、古い版のディレクトリとKodiのM3U参照先を控えます。Phase 1・1.1.0のSQLiteのどちらからも移行できます。
2. 以下を新しい版のフォルダーで実行します。バックアップは元のDBを読み取り、整合性を確認したうえで別名に作成します。アップグレード後は既存DBを絶対パスで指定し、版を更新してもDBを移動させない運用にします。

   ```bash
   cd "$HOME/.local/share/worldtv/WorldTV-1.2.0"
   python3 -m worldtv --version
   python3 -m worldtv --db "$DB" backup-db "$DB.before-1.2.0"
   python3 -m worldtv --db "$DB" classify
   python3 -m worldtv --db "$DB" status
   ```

3. 初回のDB操作は追加テーブルとスキーマ番号2を1トランザクションで作成します。既存の局・配信・出典・検証・権利データを保持します。短時間デコードの成功はL2として扱います。初回は [README.md](README.md) の実行前検査を済ませ、少数で動かします。旧版の自動キューが開いている場合は、新版の `auto --cancel` で閉じてから局を絞って開始します。
4. 切り戻す場合は新版の検証を停止し、 `"$DB.before-1.2.0"` を**別名**に複製して旧版の `--db` に指定します。1.1.0はスキーマ番号2を受け付けないため、バックアップを使います。新版のDBに追加した結果は元のDBファイルに残ります。両版を同じDBに対して実行しないでください。
5. 旧版のプログラム、M3UとKodiでの参照先は別に保持します。切り戻し時にKodiの参照先を以前のものに戻せます。新版で異常が起きても、旧DBやM3Uを上書きして復旧する必要はありません。

Phase 1で未完了の手動バッチが残っている場合は、 `probe --resume` を先に実行してください。GitHubの公開、自動更新、Kodi設定の変更はこの手順の利用者が明示的に実施する操作です。
