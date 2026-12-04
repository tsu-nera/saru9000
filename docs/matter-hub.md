# Matter Hub（Google Home への橋）

HA の entity を Matter ブリッジ `saru9000` として Google Home に見せる。Google のルーティンは、ここに出た機器（script はコンセント型に見える）をオンにして HA を動かす。

```
声 → Google のルーティン → Nest（Matter の hub）→ matter-hub（vaio:5540）→ HA の script
```

- 設定は `home/compose.yaml` の `matter-hub`、ブリッジの中身は Web UI（:8482）か `home/matter_hub.py`
- 公開する機器は HA の entity label `matter` で選ぶ

## 機器を足す

1. HA の entity に label `matter` を付ける（`labels` は置き換えなので既存の label も渡す）
2. `python3 home/matter_hub.py devices` に出たことを確かめる
3. 15 秒ほどで Google Home アプリの「家にあるデバイス」に出る。出ない時は下の「Google が受け付けない機器」
4. 載ったが Offline（声では「〇〇は現在利用できません」）なら `docker restart matter-hub`。Google が購読し直して online になる。`matter_hub.py kick` だけでは直らないことがある

script は ON で実行され、すぐ OFF に戻る。

## Google が受け付けない機器

ブリッジに Google が受け付けない機器が1つでも入っていると、次の2つが起きる。どちらも画面にもログにも理由は出ない。

- その機器と一緒に足した機器が、Google に出てこない（既に出ている機器は動き続ける）
- 登録し直す時に、Google のクラウドが登録全体を拒否する（スマホの logcat に `RPC InsertCHIPDevice returned code ABORTED`、画面は「Google に接続できません」）

温度センサー（`sensor.*_temperature`）がこれに当たった。センサー類を足して同期が止まったら、その機器を外す。

切り分けは、公開条件を `pattern` で1機器ずつにして足していく（`PUT /api/matter/bridges/<id>` に `filter.include`）。受け付けられる機器は足して 15 秒ほどで Google Home アプリに出る。

## 登録し直す（リンクを解除した・ブリッジを作り直した時）

リンクを解除すると、Google の個人のルーティンからその機器のアクションが黙って消える。解除の前に全ルーティンの中身を控える。

### 前提

- Google Home Developer Console（console.home.google.com）のプロジェクト `saru9000` に、Matter integration として VID `0xFFF1` / PID `0x8000` を登録してある。無いと「未認定のデバイス」の警告が出る
- スマホは Nest と同じ Wi-Fi にいて、Tailscale（VPN）を切る。別のネットワーク（IoT 用 AP など）からだと、Hub との登録は通っても Google のクラウドが `ABORTED` で拒否する

### 手順

1. vaio は普段、有線だけで広告している。建物の Wi-Fi は無線の端末が出した mDNS を有線へ流さないので、このままではスマホが Hub を見つけられない。登録の間だけ次の配置にする
   - IoT 用 AP（ap0）を止める。無線カードが1枚なので、AP と建物 Wi-Fi を同時に動かすとチャンネルの掛け持ちでパケットが落ち、登録の最後で途切れる
   - vaio の wlan0 を建物の Wi-Fi につなぐ（`sudo nmcli con up <SSID> ifname wlan0`）
   - `HAMH_MDNS_NETWORK_INTERFACE: wlan0` の override を重ねて matter-hub を上げ直す（`docker compose -f compose.yaml -f <override> up -d matter-hub`）
2. ブリッジの公開条件を、確実に通る1機器（script 1つ）に絞る
3. スマホで登録する。adb なら `am start -a android.intent.action.VIEW -d '<QR の中身 MT:...>'` で Google Play 開発者サービスの登録画面が開く（QR の中身は `GET /api/matter/bridges` の `commissioning.qrPairingCode`）。アプリの選択で Google Home →「デバイス接続完了」まで約 30 秒
4. `commissioning.isCommissioned` が true で、fabric の `rootVendorId` が 24582（Google）になったことを確かめる
5. 公開条件を label `matter` に戻す。残りの機器が Google Home アプリに出るのを待つ
6. 配置を戻す: `docker compose up -d matter-hub`（広告を有線へ）→ wlan0 を切断 → IoT 用 AP を上げる。戻した後、matter-hub のログに Nest からの `Subscribe successful` が出ることを確かめる
7. ルーティンを直す
   - 個人のルーティン: 控えを見て機器のアクションを足し直す
   - 家族のルーティン（スクリプト）: 機器は名前で解決されるので、エディタで「検証」して保存し直す
8. ルーティンを web から1つ実行し、HA の script の `last_triggered` が動くことを確かめる

ルーティンの読み書きは、Google にログイン済みの Chrome で行う。

- 一覧と家族のルーティンのエディタ: `home.google.com` → 自動化
- 個人のルーティンの中身と編集: `https://assistant.google.com/settings/routines/overview/<routine id>`（「アクションを追加」→「スマートホーム デバイスの調整」→ 機器 →「オン / オフにする」→ 保存）。保存せずに離れると黙って破棄される
- 一覧の ▶ を押すとその場で実行される。確かめるのに使えるが、読むだけの時は押さない
