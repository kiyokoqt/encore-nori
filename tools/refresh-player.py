#!/usr/bin/env python3
"""Refresh the public player assets in a patched innertube-music checkout."""

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path
from urllib.request import urlopen

YOUTUBE = "https://www.youtube.com"
MAX_PLAYER_BYTES = 12 * 1024 * 1024


def fetch(path):
    with urlopen(YOUTUBE + path, timeout=20) as response:
        data = response.read(MAX_PLAYER_BYTES + 1)
    if len(data) > MAX_PLAYER_BYTES:
        raise ValueError("YouTube player response exceeded the size limit")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="Patched innertube-music checkout")
    parser.add_argument("--include", action="append", default=[], help="Also prepare an observed player ID")
    args = parser.parse_args()
    solver = args.checkout.resolve() / "solver"
    manifest = solver / "player.json"
    iframe = fetch("/iframe_api").decode().replace(r"\/", "/")
    version = re.search(r"/s/player/([0-9a-f]{8})/", iframe)
    if version is None:
        raise ValueError("YouTube iframe API did not identify a player version")
    current = version[1]
    manifest_data = json.loads(manifest.read_text()) if manifest.exists() else []
    known = manifest_data if isinstance(manifest_data, list) else [manifest_data]
    if isinstance(manifest_data, dict) and (solver / "player.js").exists():
        (solver / "player.js").replace(solver / f"player-{manifest_data['id']}.js")
    versions = list(dict.fromkeys([current, *args.include, *(item["id"] for item in known)]))[:3]
    players = [prepare(solver, player_id, known) for player_id in versions]
    if players != manifest_data:
        pending = manifest.with_suffix(".new")
        pending.write_text(json.dumps(players) + "\n")
        pending.replace(manifest)


def prepare(solver, player_id, known):
    if re.fullmatch(r"[0-9a-f]{8}", player_id) is None:
        raise ValueError("Invalid player ID")
    output = solver / f"player-{player_id}.js"
    for item in known:
        if item["id"] == player_id and output.is_file():
            print(f"Player {player_id} already prepared")
            return item
    source = fetch(f"/s/player/{player_id}/player_es6.vflset/en_US/base.js")
    stamp = re.search(rb"signatureTimestamp\s*:\s*(\d{5})(?!\d)", source)
    if stamp is None:
        raise ValueError(f"Player {player_id} did not publish a signature timestamp")
    with tempfile.TemporaryDirectory(dir=solver) as directory:
        temp = Path(directory)
        raw = temp / "base.js"
        raw.write_bytes(source)
        generated = temp / "player.js"
        with generated.open("wb") as stream:
            subprocess.run(
                ["node", str(Path(__file__).with_name("preprocess-player.js")),
                 str(solver / "bundle.js"), str(raw)],
                stdout=stream, check=True,
            )
        generated.replace(output)
    print(f"Prepared player {player_id} (signature timestamp {int(stamp[1])})")
    return {"id": player_id, "signature_timestamp": int(stamp[1])}


if __name__ == "__main__":
    main()
