"""home/ の変更を vaio の HA に反映する。iiyama・mouse・vaio のどこからでも同じように動き、出力は JSON。

vaio の checkout を origin/main まで進め、前回反映したコミットからの home/packages の差分を見て、
変わった domain を reload する。reload の無い domain（adaptive_lighting・light など）や、
初めて足した domain（rest_command を初めて書いた時など）があれば HA を再起動する。
どちらの前にも HA の設定チェックを通し、通らなければ何もしない。

    python3 home/deploy.py            # 反映する
    python3 home/deploy.py --dry-run  # 何を reload / 再起動するかだけ出す（vaio の checkout も進めない）

home/dashboards は再読み込みが要らない（ブラウザの再読み込みだけ）。git 外の home/config は扱わない。
"""

import argparse
import json
import re
import sys
import time
import urllib.error

import ha

PACKAGES = "home/packages"
# 前回反映したコミット。無い時（初回）は反映前の HEAD を使う
STATE = ".git/saru-home-deployed"
REPO = "repo/saru9000"
TOP_KEY = re.compile(r"^([a-z_]+):", re.M)


def git(args: str) -> str:
    return ha.ssh(f"cd {REPO} && git {args}")


def keys_at(rev: str, path: str) -> set[str]:
    """そのコミットでのファイルの最上位キー（= HA の domain）。無いファイルは空。"""
    try:
        return set(TOP_KEY.findall(git(f"show {rev}:{path}")))
    except SystemExit:
        return set()


def all_keys(rev: str) -> set[str]:
    """そのコミットの packages 全体に出てくる domain。ファイルごとに ssh しないよう git grep 1回で引く。"""
    return set(TOP_KEY.findall(git(f"grep -hE '^[a-z_]+:' {rev} -- '{PACKAGES}/*.yaml'")))


def plan(base: str, target: str) -> dict:
    changed = [p for p in git(f"diff --name-only {base} {target} -- {PACKAGES}").split() if p.endswith(".yaml")]
    domains: set[str] = set()
    for path in changed:
        domains |= keys_at(base, path) | keys_at(target, path)
    reloadable = {d["domain"] for d in json.loads(ha.rest("GET", "/api/services")) if "reload" in d["services"]}
    new = all_keys(target) - all_keys(base)
    restart = sorted((domains - reloadable) | new)
    return {
        "base": base[:7],
        "target": target[:7],
        "changed": changed,
        "restart_because": restart,
        "reload": [] if restart else sorted(domains & reloadable),
    }


def check_config() -> None:
    r = json.loads(ha.rest("POST", "/api/config/core/check_config", timeout=120))
    if r["result"] != "valid":
        raise SystemExit(json.dumps({"check_config": r}, ensure_ascii=False, indent=1))


def wait_restarted(timeout: int = 300) -> None:
    time.sleep(10)
    end = time.time() + timeout
    while time.time() < end:
        try:
            if json.loads(ha.rest("GET", "/api/config", timeout=10)).get("state") == "RUNNING":
                return
        except (urllib.error.URLError, ConnectionError, TimeoutError, json.JSONDecodeError):
            pass
        time.sleep(5)
    raise SystemExit(f"HA did not come back within {timeout}s")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    git("fetch -q origin main")
    target = git("rev-parse origin/main")
    head = git("rev-parse HEAD")
    base = ha.ssh(f"cd {REPO} && cat {STATE} 2>/dev/null || true") or head
    out = plan(base, target)
    if args.dry_run:
        print(json.dumps(out, ensure_ascii=False, indent=1))
        return

    # main 以外のブランチや手元の変更があれば止まる
    git(f"merge --ff-only -q {target}")
    if out["restart_because"] or out["reload"]:
        check_config()
    if out["restart_because"]:
        try:
            ha.call("homeassistant.restart", [], {})
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            pass  # 再起動で接続が切れる
        wait_restarted()
        out["restarted"] = True
    for domain in out["reload"]:
        ha.call(f"{domain}.reload", [], {})
    ha.ssh(f"cd {REPO} && echo {target} > {STATE}")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    sys.exit(main())
