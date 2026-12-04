# home

家の機器の確認・操作のしかたと、コードや HA からは分からない落とし穴。設置・入れ直しの手順は README.md。Tasker（スマホ）は `tasker/AGENTS.md`。

## 原則

- 機器の正本は HA。entity ID・表示名・Area・状態は HA に問い合わせる。HA に載らない補足（型番・赤外線仕様・ID）は `~/repo/agent-private/home/`（台帳 `README.md`、機器ごとは `devices/`）
- 操作は HA 経由。メーカーの API を直接叩くのは HA を挟まない切り分けの時だけ
- スクリプトは iiyama・mouse・vaio のどれでも同じように動き、出力は JSON。worktree から実行しても main checkout の `.env` を読む。vaio 上では ssh を挟まず手元で実行する
- 秘密値（`.env`、vaio の git 外 `home/config/secrets.yaml`）は表示・ログ出力しない

## やりたいこと → コマンド

汎用の道具の使い方と、repo の外にある手順だけを載せる。特定の entity に `ha.py call` / `history` を当てはめただけの行は足さない（値・初回の投入はその YAML のコメント）。

| やりたいこと | コマンド |
|---|---|
| Area・ドメインで絞って状態を見る | `python3 home/ha.py states --area mein` / `--domain light`（area_id は `ws config/area_registry/list`） |
| 1 entity の詳細 | `python3 home/ha.py state light.xxx` |
| service を呼ぶ（複数 entity 可） | `python3 home/ha.py call light.turn_on light.xxx light.yyy --data '{"brightness_pct": 30}'` |
| いつ何が変わったか | `python3 home/ha.py history script.xxx light.xxx --minutes 30`（script は `on` が実行中） |
| automation・script が何をしたか（分岐・変数・返り値） | `python3 home/ha.py ws trace/list '{"domain": "automation", "item_id": "…"}'` で `run_id` を引き、`trace/get`（同じ payload に `"run_id": "…"`）。HA が残すのは直近の数回だけ |
| entity ID・表示名・Area を変える | `python3 home/ha.py ws config/entity_registry/update '{"entity_id": "…", "new_entity_id": "…"}'`（Area は device ごとなら `config/device_registry/update`） |
| integration の entry を探す・無効化 | `python3 home/ha.py ws config_entries/get '{"domain": "…"}'` / `config_entries/disable` |
| 部屋の様子を見る（C270） | `python3 home/camera.py on` → `snap -o <scratchpad>/snap.jpg` → 画像を読む → `off` |
| Tapo の静止画 | `python3 home/camera.py tapo snap -o <scratchpad>/tapo.jpg [--lights]`（暗い時間帯は黒・紺の物が潰れるので `--lights`） |
| Tapo の首振り | `python3 home/camera.py tapo move left 2`（left/right/up/down、回数、`--speed`） |
| Tapo で部屋を見回す | `python3 home/camera.py tapo sweep -o <scratchpad>/sweep --lights` → `sheet.jpg` を読む |
| Google Home に見せている機器・読み直させる | `python3 home/matter_hub.py devices` / `kick` |
| 声で Google に頼んで結果を見る | `python3 home/voice.py say "OK Google、、、〇〇をオンにして" --expect <entity_id>` |
| 家の音を録る（agent が確かめる） | `python3 home/voice.py record --seconds 30 -o <scratchpad>/home.wav`（裏で流しながら鳴らす） |
| 家の音をヘッドホンで聞く（人が確かめる・iiyama 専用） | `python3 home/voice.py listen --seconds 40 -o <scratchpad>/home.wav`（既定の出力がヘッドホンでなければ拒む） |
| 録った wav を文字起こし | `python3 home/voice.py transcribe <scratchpad>/home.wav` |
| Google Home アプリを見る・押す | `python3 home/waydroid.py start` → `shot -o <scratchpad>/home.png` → `tap X Y` |
| Google のスピーカーに読み上げさせる（automation からも `script.speak` を通す） | `python3 home/ha.py call script.speak --data '{"message": "…", "speaker": "kitchen", "only_when_home": false}'`（`speaker` は main / kitchen） |
| SwitchBot・Remo を HA 抜きで確認 | `python3 home/switchbot.py devices` / `python3 home/ir/<機器>.py on`（Remo ローカル API。建物 Wi-Fi 内からのみ） |
| vaio の routine で定期実行する | `home/routines/*.md` に置く（vaio の `~/.config/routine/dirs` に登録済み） |
| YouTube の曲を Music Assistant のライブラリに入れる（プレイリストへの追加は Music Assistant の画面） | `python3 home/music.py download <URL>` |
| core・声で頼める文（HA の sentence trigger）を足す | `home/packages/voice_commands.yaml` |
| `home/` の変更を vaio の HA に反映 | merge 後に `python3 home/deploy.py`（先に `--dry-run` で reload か再起動かを見る）。`www/` を初めて作った時と git 外の `home/config` を変えた時は対象外で、HA の再起動が要る。`home/dashboards/*.yaml` はブラウザの再読み込みだけでよい |

## 検証ループ（人を介さずに確かめる）

HA の設定や Google 連携を変えたら、入力と観測を組み合わせて agent だけで確かめる。

| 入力 | 観測 |
|---|---|
| HA の service（`ha.py call`） | HA の state・履歴（`ha.py state` / `history`） |
| Google Home アプリのタップ（`waydroid.py tap`） | 部屋の明るさ（`camera.py snap`。消灯時は真っ黒） |
| vaio のスピーカーで話しかける（`voice.py say`） | vaio のマイクの文字起こし（`voice.py` の `transcript`） |
| | Google Home アプリの表示（`waydroid.py shot`） |

判定は `last_triggered`（`voice.py --expect`）→ 機器の state → カメラの順。返事の中身は `transcript` で見る。録音のどこで鳴ったかは 0.1 秒ごとの RMS で分かる。

- 合成音声で試す時は Google Home アプリで Voice Match をオフにする。オンだと「ねえグーグル」以外の wake word にほぼ反応せず、既製ルーティンは本人と判定された声でしか動かない
- core（wake word ミク/サル）は試験音声に反応しない
- Waydroid の表示言語が英語だと既製ルーティンの開始フレーズも英語で出る。`settings put system system_locales ja-JP` と `setprop persist.sys.locale ja-JP` の後に Waydroid を再起動
- Waydroid（mouse）は NAT 内なので Cast 機器のページ（設定・再起動）は「Not available」。クラウド経由の機器一覧と自動化は使える
- `waydroid shell` は受け取った stdin/stdout/stderr のファイルを root 所有に変える。直接呼ばず `waydroid.py` を使う
- 表示条件付きのカード（花粉・防災の地図）を確かめる時は、しきい値を一時的に変えて `template.reload` し、確認後に戻す

## 状態と判定

- 本人の状態（`sensor.activity` など）は領域ごとの1ファイル（`home/packages/activity.yaml`）の trigger-based template で持ち、遷移もそこにだけ書く。automation は状態を読むだけ。手で直すのはイベント（`activity_set`）。理由は `docs/adr/001-state-centered-home-automation.md`
- `sensor.activity` の state trigger には `not_from: [unavailable, unknown]` を付ける（`from:` で見るなら `not_to:`）。template の reload・HA の再起動で `unavailable` を挟んで元の状態に戻り、起床・就寝の遷移として拾われる
- 機械（agent・core・Matter Hub など）は本人とは別の HA ユーザーの token を使う。本人ユーザーの service 呼び出しは手の操作として `awake` に数えるため。新しい経路を足す時も本人の token を渡さない
- state・attribute・イベントの値は英語。日本語は表示名・`reason`・description だけで、値と表示の対応はダッシュボードに置く
- 判定（在宅か・起きたか等）は LLM がその場で決めず、`home/packages/judgments.yaml` の entity を名前で呼ぶ。一覧は label `judgment` で引く（`ws config/label_registry/list`、entity の labels）
- 今の状態は `binary_sensor` / `sensor` で名前は `<対象>_<状態>`、attribute `reason` に根拠。問い合わせは `script.check_<対象>` で `{result, reason}` を返す。判定は本人の状態（`sensor.activity`）を見ず今の様子だけを答え、結果で状態を変えるかは呼ぶ側が決める
- 中身（YAML の式・Python）を変えても entity ID は変えない。重くなった判定やテストが要る判定は Python に移し（`bed_check.py` のように）、結果を同じ entity に書く
- どの判定・遷移にテストを書くかは `docs/test-guidelines.md`
- 判定の entity を足したら label `judgment` を付ける（labels は置き換えなので既存の label も渡す）

## 落とし穴

複数のファイルにまたがるものと、repo にファイルが無い相手（HA の UI・Google・スマホのアプリ）のものだけを書く。1つのファイルに結び付くものはそのファイルのコメント、機器ごとの事実は agent-private の `devices/`。

### HA

- script・automation は `home/packages` に書く。UI で試したら packages に移し、git 外の `home/config/scripts.yaml` / `automations.yaml` から消す（同じ key が両方にあると重複になる）
- registry と config entry の操作は websocket にしか無い（REST に無い）。`ha.py ws` を使う。vaio 上で動かすにはユーザーが docker グループに要る
- integration の追加は REST の config flow: `POST /api/config/config_entries/flow`（`{"handler": "<domain>"}`）→ 返った `data_schema` の項目を `POST /api/config/config_entries/flow/<flow_id>` へ。OAuth の integration はブラウザでの承認が要る。承認後に my.home-assistant.io の 404 や HA の 500 が出ても entry はできていることがあるので、まず `config_entries/get` を見る
- Area は mein・genkan（玄関・キッチン）・mochimono（持ち物）・network。device に入れれば entity は受け継ぐ。device の無い entity（`home/packages` の template sensor など。YAML には書けない）は、物・場所に結び付くものだけ `ws config/entity_registry/update` で入れる。家全体・抽象的なもの（天気・カレンダー・Claude 使用率）と automation・script・input_* は入れない。core は area 指定を拒むので agent の操作には効かず、効くのは声の「電気つけて/消して」（`area_id: mein`）
- 日本語名から作られた entity ID は中国語読みになる（`light.sumatodian_qiu_zuo` など）。integration を足したら `ws config/entity_registry/update` でローマ字に付け替える
- entity registry の `labels` は置き換え。`config/entity_registry/update` で label を足す時は、付いている label（`script.tadaima` / `script.ittekimasu` の `matter` など）も含めて渡す。core が動かしてよい script は label `core` で決まり、付け外しは core の再起動で反映される
- trigger-based template の直下の `variables:` は actions より前に評価される。`rest_command` の `response_variable` を使う計算は actions の中の `- variables:` ステップに書く
- trigger の無い template entity に attribute を足すと、`template.reload` の後も attribute が出ない（描画の後に前回の state の attribute で上書きされる）。入力の entity が変わるか HA を再起動すると出る。`homeassistant.update_entity` では出ない
- 声や script で機器が動かないのに trace が `finished` なら、まず `config_entries/get` で `setup_retry` を見る。`unavailable` の entity への service 呼び出しはエラーにならず空振りする。クラウド系が揃って `Could not contact DNS servers` なら HA コンテナの `/etc/resolv.conf` に nameserver が無い（起動時のホストの中身を写して追従しない）。`docker restart homeassistant` で直る
- REST（`POST /api/states`）で作った entity（騒音・画面時間）は HA を再起動すると次の送信まで消え、registry に載らない（Area に入れられない）
- 組み込みパネル（エネルギー・照明・空調など）は既定でサイドバーに出ない。出すのは `ha.py ws frontend/update_panel '{"url_path": "energy", "show_in_sidebar": true}'`
- ダッシュボードの `url_path` はハイフン必須で、作った後は変えられない

### 機器

- notify の service 名（`notify.mobile_app_<device>`）は登録時の device 名のまま。HA で device を改名しても変わらない
- PC への通知（go-hass-agent）は、その PC が起きて HA に繋がっている間しか届かない。sleep 中は 500（`not connected to local push notifications`）で失敗し、後から届かない。スマホは端末の Tailscale が切れていても届く
- 赤外線機器の state は最後に送ったコマンドで、実機の状態ではない。取りこぼしもある。点いたかはカメラで確かめる
- Tapo の新しいファームウェア（暗号方式 TPAP）は HA の TP-Link integration が「Unsupported device」で拒否する。Matter 対応品は Matter で取り込む（`matter-server` → HA の Matter integration）。機器は vaio の `iot24`（ap0）に繋ぎ、firewalld の zone `iot` で mdns を開けてある。そのため RTSP も vaio からしか届かない
- SwitchBot は BLE 直結（vaio 内蔵 BT）だと接続が詰まるので Cloud integration を使う

### Google

- 機器を増やすと、Google Home には載るが Offline のまま（声では「〇〇は現在利用できません」）。Google が機器を登録した後に `docker restart matter-hub` すると、Google が購読し直して online になる。`matter_hub.py kick` だけでは直らないことがある。script は Google からコンセント型の機器に見え、ON で実行・すぐ OFF に戻る
- Google 側の機器名をルーティンの開始フレーズと同じにすると、そのフレーズで「うまく理解できませんでした」になる。Google は HA 側の改名に追従しないので、名前を変えるなら entity ID ごと変えて別の機器として登録させる
- Cast（Nest Mini 等）で鳴らすと、スピーカーが HA の `/api/tts_proxy/*.mp3` を取りに来る。vaio の firewalld（建物 Wi-Fi 側）は 8123 と Music Assistant の配信 8097 を Google の機器の IP にだけ開けてある（建物 Wi-Fi は共有なので全開放しない）。IP が DHCP で変わると「Failed to cast media ... Reachable from the cast device」で無音になる
- Google スピーカーの返事は vaio のマイクではかなり小さく録れる。`voice.py` は `dynaudnorm` で持ち上げてから文字起こしする

### dailybuild との分担

- 騒音・画面時間・外気などの表示用 sensor を dailybuild の取得対象に足さない（dailybuild は元の sensor を読む。経路が2本になる）
