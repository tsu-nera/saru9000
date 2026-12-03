"""起床の判定: Tapo C220 で1枚撮り、床に寝袋が広がっていないか・人が横になっていないかを claude -p に答えさせて HA の input_select.ohayo_bed に書く。

script.check_awake（packages/judgments.yaml）が bed_check.sh 経由で vaio 上で呼ぶ（目覚ましの前の ohayo_alarm と、起床の後の ohayo_bed_reminder が呼ぶ）。
撮る間だけ privacy mode を切り、画像は判定後に消す（残すのは判定結果だけ）。

    python3 home/bed_check.py [--keep IMAGE]   # --keep は手で確かめる時だけ。画像を残す
"""

import argparse
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path

from camera import ptz, snap_tapo
from ha import call

PRIVACY = "switch.tapo_c220_privacy"
RESULT = "input_select.ohayo_bed"
# privacy mode を切ってから 3 秒では赤外線に切り替わる前で真っ黒、11 秒で写った（2026-11-21）
SETTLE_AFTER_PRIVACY_OFF = 15
# 下いっぱいで部屋の北側の床（寝る場所）が入る。privacy mode で向きが変わるかは未確認なので毎回向け直す
TILT_DOWN_TIMES = 5

PROMPT = """{path} を Read で見て答えてください。

一人暮らしの部屋を窓側の天井近くから玄関の方へ見下ろしたカメラの画像です（照明が消えていると赤外線の白黒）。
寝ている間は、クリーム色の寝袋を部屋の床に広げています。起きると寝袋を丸めて黒いベルトで留め、部屋のどこかに置きます。置き場所は日によって変わります。

床に寝袋が広がっていない、かつ床に人が横になっていなければ yes。
丸めた寝袋がどこにあっても、床に黒いヨガマットだけが敷いてあっても yes です。
床に寝袋が広がっている・人が横になっている・画像が暗すぎて判断できないなら no。
yes か no の1語だけを答えてください。"""


def judge(image: Path) -> str:
    """claude -p に画像を見せて 'yes' / 'no' を返す。それ以外の返事は例外。"""
    claude = shutil.which("claude") or str(Path.home() / ".local/bin/claude")
    # claude.ai のコネクタと auto memory を入れない（memory の agent-sdk-isolation）
    env = {**os.environ, "ENABLE_CLAUDEAI_MCP_SERVERS": "false", "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    r = subprocess.run(
        [claude, "-p", PROMPT.format(path=image), "--model", "sonnet", "--allowedTools", "Read",
         "--strict-mcp-config", "--output-format", "text"],
        cwd=image.parent, env=env, capture_output=True, text=True, timeout=180, stdin=subprocess.DEVNULL,
    )
    if r.returncode != 0:
        raise RuntimeError(f"claude failed: {r.stderr.strip()[:300]}")
    return parse_answer(r.stdout)


def parse_answer(text: str) -> str:
    words = text.strip().lower().strip(".。 ").split()
    if len(words) == 1 and words[0] in ("yes", "no"):
        return words[0]
    raise RuntimeError(f"unexpected answer: {text.strip()[:100]!r}")


def snap_with_privacy_off() -> bytes:
    call("switch.turn_off", [PRIVACY], {})
    try:
        ptz("down", TILT_DOWN_TIMES, 1.0)
        time.sleep(SETTLE_AFTER_PRIVACY_OFF)
        return snap_tapo()
    finally:
        call("switch.turn_on", [PRIVACY], {})


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--keep", help="画像をこのパスに残す（手で確かめる時だけ）")
    args = p.parse_args()

    workdir = Path(tempfile.mkdtemp(prefix="bed-check-"))
    image = workdir / "snap.jpg"
    try:
        image.write_bytes(snap_with_privacy_off())
        if args.keep:
            shutil.copy(image, args.keep)
        answer = judge(image)
        option = "awake" if answer == "yes" else "asleep"
    # どの失敗でも HA には failed を返す（呼ぶ側は awake と扱わない）。ha.py・camera.py は SystemExit で失敗を投げる
    except (Exception, SystemExit) as e:  # noqa: BLE001
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        option = "failed"
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    call("input_select.select_option", [RESULT], {"option": option})
    print(json.dumps({"result": option}, ensure_ascii=False))


if __name__ == "__main__":
    main()
