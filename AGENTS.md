# saru9000

- 家の機器（照明・カメラ・エアコン等）の確認・操作は Home Assistant 経由。手順とコマンドは `home/AGENTS.md`
- 機器の正本は HA。HA に載らない補足（台帳・機器ごとの詳細・物件）は非公開の `~/repo/agent-private/home/`。機器を設置・HA に組み込んだら同じ作業の中でそこを書き足す（repo は public なので家の情報を tracked ファイルに書かない）
- merge しても vaio には反映されない（反映は `home/deploy.py`・`agent/deploy.sh`）。そのため create-issue の autopilot 判定では、vaio での確認を「## 検証」に分ければ「検証がローカルで閉じる」とみなす
- ディレクトリで作業する前に、そこの `AGENTS.md` を読む（`home/`・`agent/core/`・`agent/web/`）

## 文書の置き場所

- 特定の行に結び付く落とし穴は、そのコードや YAML のコメント
- コードから分からない作業の決まり・確かめ方・落とし穴は、そのディレクトリの `AGENTS.md`（`CLAUDE.md` は `@AGENTS.md` だけ）
- テストを書く範囲と確かめ方は `docs/test-guidelines.md`（issue-to-pr が Test plan を立てる時に読む）
- README は人向けに、何をするものか・前提・起動・設置の手順だけ
- コードの動きの言い換え、設定値・計測値、決めた経緯は書かない（正本はコード・HA、経緯は Issue）
