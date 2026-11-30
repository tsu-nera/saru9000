# saru9000

- 家の機器（照明・カメラ・エアコン等）の確認・操作は Home Assistant 経由。手順とコマンドは `home/AGENTS.md`
- 機器の正本は HA。HA に載らない補足（台帳・機器ごとの詳細・物件）は非公開の `~/repo/agent-private/home/`。機器を設置・HA に組み込んだら同じ作業の中でそこを書き足す（repo は public なので家の情報を tracked ファイルに書かない）
- ディレクトリで作業する前に、そこの `AGENTS.md` を読む（`home/`・`home/tasker/`・`agent/core/`・`agent/web/`）

## 文書の置き場所

- 落とし穴は、関係するファイルが1つに決まるならそのファイル（コード・YAML）のコメント。機能を足したついでに AGENTS.md へ書き足さない
- `AGENTS.md` に書くのは、複数のファイルにまたがる作業の決まり・確かめ方・落とし穴と、repo にファイルが無い相手（HA の UI・Google・スマホのアプリ）の落とし穴だけ（`CLAUDE.md` は `@AGENTS.md` だけ）。1つの話題で数行を超えるなら、そのサブディレクトリに `AGENTS.md` を分ける
- 機器ごとの事実（型番・ファームウェア・ID・その機器だけの癖）は agent-private の `home/devices/`
- テストを書く範囲と確かめ方は `docs/test-guidelines.md`（issue-to-pr が Test plan を立てる時に読む）
- README は人向けに、何をするものか・前提・起動・設置の手順だけ
- コードの動きの言い換え、設定値・計測値、決めた経緯は書かない（正本はコード・HA、経緯は Issue）
