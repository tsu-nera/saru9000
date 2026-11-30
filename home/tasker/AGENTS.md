# home/tasker

スマホ（Xiaomi）の Tasker で動く `.bsh` と、Tasker を触る時の落とし穴。adb の一般的な操作は `android-adb` スキル。

## コマンド

| やりたいこと | コマンド |
|---|---|
| スクリプトを直す | `*.bsh` を直して `adb push home/tasker/<f>.bsh /sdcard/Download/saru9000/`。Tasker 側は `return source("/sdcard/Download/saru9000/<f>.bsh");` の1行なので触らない。結果は同じ場所の `battery.log` |
| スマホ経由の電池残量の最後の値を聞く | `set -a; . ./.env; set +a; curl -s "$TASKER_HTTP_URL$TASKER_HTTP_PATH"`（機器ごとに `level` と `at`（epoch 秒）） |

## 落とし穴

- 設定値（HA の URL・webhook ID・WiMAX のパスワード・TICKR のアドレス）はスマホの `/sdcard/Download/saru9000/config.properties` にだけ置く。repo には書かない
- プロファイル・タスクの書き出し（XML）は agent-private の `home/tasker/`（HTTP のパスを含むので public に置かない）。画面で変えたら「データ → バックアップ」で書き出し直す
- adb で `/sdcard/Android/data/net.dinglisch.android.taskerm/` を先に作ると Tasker から読めなくなる（EACCES）。置き場は `/sdcard/Download/saru9000/`（「すべてのファイルへのアクセス」を許可済み）
- 実行ログはオフ。`.bsh` が途中で落ちても何も残らないので、`log()` を挟んで `battery.log` で見る。`common.bsh` を `source` しても `android.content.Context` などは各ファイルで import する
- HTTP サーバー（ポート 1821）は、パスが違うと本文なしの 503 を返す
- TaskerMCP は safe mode で、作れるのは `TaskerMCP.` で始まる task だけ（profile は作れない）。シェルは「シェルで実行（Shizuku を使用）」でなく `app_block.bsh` の `shell()` を使う（MCP で作れて、固まらない）。Shizuku を使うアクションを作るなら MCP では Use Shizuku をオフで作り、adb の画面操作でオンにする。profile も adb の画面操作で作る
- 画面で編集した後は上部の「保存して適用」で保存する。保存前に強制停止すると消える
- adb で画面操作する時: 開くと前回の編集画面から再開することがある（開いたら必ず dump で画面を確かめる）。アクションはドラッグで並べ替えられず、長押しの選択が残ったまま切り取ると複数消える（並べ替えは足して古い方を消す。消しすぎたらタスク編集の「キャンセル」で保存前に戻る）。「アクションを切り替える」は入力を全部消す。一覧の長押し（削除のメニュー）は `input swipe` では効かず `input motionevent DOWN`→`sleep 1.6`→`UP` で出る。選択中のタブをもう一度押すとインポートのメニューが開く
- Shizuku は再起動後、ロック解除の後に自分でワイヤレスデバッグから立ち上がる（Wi-Fi が要る。設定画面の「起動時にスタート」は「要root」と出るがこの機種では root なしで動いた）。立ち上がらなかった時は `boot.bsh` が再起動1回につき1度通知を出すので、通知から「開始」を押す。止まっている間はイヤホンのケースの残量だけ止まる
- WiMAX は5回ログインに失敗するとロックされるので、`router.bsh` は1回失敗すると `wimax-login-failed` を置いて止まる。パスワードを確かめてから消す
