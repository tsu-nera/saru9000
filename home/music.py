"""YouTube の曲を vaio の Music Assistant のローカルライブラリに入れる。出力は JSON。

曲は music-assistant コンテナの yt-dlp で /data/media/youtube/（vaio の git 外 home/music-assistant/media/youtube/）に mp3 で落とし、
Filesystem プロバイダーを sync してライブラリに載せる。プレイリストへの追加・並べ替えは Music Assistant の画面で行う。
YouTube Music のプロバイダーは cookie が切れると止まるので、HA から流す曲はこちらに入れる（home/compose.yaml）。

    python3 home/music.py download https://music.youtube.com/watch?v=XXXXXXXXXXX [URL ...]
"""

import argparse
import json

from ha import CONFIG, ssh

MA_CONTAINER = "music-assistant"
MEDIA_DIR = "/data/media/youtube"

# HA コンテナの python で Music Assistant の API を叩く（client ライブラリと接続先・token は HA の integration のものを使い、手元に出さない）
SYNC_RUNNER = """
import asyncio, json, aiohttp
from music_assistant_client import MusicAssistantClient
entry = next(e for e in json.load(open("/config/.storage/core.config_entries"))["data"]["entries"] if e["domain"] == "music_assistant")
async def main():
    async with aiohttp.ClientSession() as s:
        async with MusicAssistantClient(entry["data"]["url"], s, token=entry["data"].get("token")) as c:
            # c.providers は購読を始めるまで空なので、サーバーに問い合わせる
            providers = [p["instance_id"] for p in await c.send_command("providers") if p["domain"] == "filesystem_local"]
            if not providers:
                raise SystemExit("Music Assistant に Filesystem プロバイダーが無い")
            await c.send_command("music/sync", providers=providers)
            print(json.dumps(providers))
asyncio.run(main())
"""


def download(url: str) -> str:
    """1曲落として、コンテナ内のファイルパスを返す。"""
    out = ssh(
        f"docker exec {MA_CONTAINER} /app/venv/bin/yt-dlp --no-playlist --quiet --no-warnings"
        f" -x --audio-format mp3 --audio-quality 0 --embed-metadata"
        f" -P {MEDIA_DIR} -o '%(title)s.%(ext)s' --print after_move:filepath '{url}'"
    )
    return out.splitlines()[-1]


def sync() -> list[str]:
    """Filesystem プロバイダーの取り込みを始める。終わるまでは待たない（新しい曲は数十秒でライブラリに出る）。"""
    return json.loads(ssh(f"docker exec -i {CONFIG['ha_container']} python3 -", stdin=SYNC_RUNNER))


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("download", help="YouTube の曲を落としてライブラリに取り込む")
    p.add_argument("urls", nargs="+")
    args = parser.parse_args()

    files = [download(url) for url in args.urls]
    print(json.dumps({"files": files, "synced": sync()}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
