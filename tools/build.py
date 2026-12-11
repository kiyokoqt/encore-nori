#!/usr/bin/env python3
"""Build Encore from the pinned upstream source and generate a Nori repository index."""

import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile


ROOT = Path(__file__).resolve().parents[1]
PLUGIN_ID = "io.github.kiyokoqt.encore"
PLUGIN_NAME = "Encore by Kiyoko"
ABOUT = "YouTube Music with Premium audio preference and standard fallback."
HOSTS = [
    "music.youtube.com", "www.youtube.com", "accounts.youtube.com", "s.youtube.com",
    "*.googlevideo.com", "i.ytimg.com", "yt3.googleusercontent.com", "lh3.googleusercontent.com",
]


def run(*args, cwd=None, env=None):
    return subprocess.run(args, cwd=cwd, env=env, check=True)


def checkout(path, repository, ref):
    path.mkdir()
    run("git", "init", "-q", cwd=path)
    run("git", "fetch", "-q", "--depth=1", f"https://github.com/{repository}.git", ref, cwd=path)
    run("git", "checkout", "-q", "--detach", "FETCH_HEAD", cwd=path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", default="0.2.1")
    parser.add_argument("--wasi-sdk", required=True, type=Path)
    parser.add_argument("--output", default=ROOT / "dist", type=Path)
    parser.add_argument("--download-base", help="Optional HTTPS URL for the directory hosting the package")
    args = parser.parse_args()
    if not re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", args.version):
        parser.error("--version must have numeric major, minor and patch components")
    if args.download_base and not args.download_base.startswith("https://"):
        parser.error("--download-base must use HTTPS")
    wasi = args.wasi_sdk.resolve()
    for executable in ("clang", "llvm-ar"):
        if not os.access(wasi / "bin" / executable, os.X_OK):
            parser.error(f"missing WASI SDK executable {executable}")
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="encore-") as work:
        work = Path(work)
        host, plugins, library, quickjs = (work / name for name in ("nori", "plugins", "innertube", "quickjs"))
        checkout(host, "norifm/nori", "v1.3.3")
        checkout(plugins, "norifm/nori-plugins", "refs/tags/youtube-music-0.8.7")
        checkout(library, "filipton/innertube-music", "a5b0b8e57d51b08d1088a095163cd94fb61ecee9")
        checkout(quickjs, "quickjs-ng/quickjs", "refs/tags/v0.17.0")
        for path, patch in (
            (host, "require-api8.patch"),
            (plugins, "premium-cipher-provider.patch"),
            (library, "premium-cipher-library.patch"),
        ):
            run("git", "apply", str(ROOT / "patches" / patch), cwd=path)

        workspace = plugins / "Cargo.toml"
        workspace.write_text(workspace.read_text().replace(
            '{ git = "https://github.com/norifm/nori" }',
            '{ path = "../nori/crates/plugin-sdk" }',
        ))
        crate = plugins / "youtube-music"
        cargo = crate / "Cargo.toml"
        manifest = cargo.read_text().replace(
            'git = "https://github.com/filipton/innertube-music"',
            'path = "../../innertube"',
        )
        cargo.write_text(re.sub(r'(?m)^version = "[^"]+"$', f'version = "{args.version}"', manifest, count=1))
        (crate / "README.md").write_text((ROOT / "PLUGIN.md").read_text())
        locale = crate / "strings/en.toml"
        locale.write_text(re.sub(r'(?m)^about = "[^"]+"$', f'about = "{ABOUT}"', locale.read_text(), count=1))
        # The stock plugin icon belongs to the upstream provider. Nori will draw its default icon.
        (crate / "icon.png").rename(work / "upstream-icon.png")

        env = {
            **os.environ,
            "NORI_QUICKJS_DIR": str(quickjs),
            "CC_wasm32_wasip2": str(wasi / "bin/clang"),
            "AR_wasm32_wasip2": str(wasi / "bin/llvm-ar"),
        }
        # Upstream pack.py always reads the result from its workspace target directory.
        if target := env.get("CARGO_TARGET_DIR"):
            target_dir = Path(target).resolve()
            target_dir.mkdir(parents=True, exist_ok=True)
            (plugins / "target").symlink_to(target_dir, target_is_directory=True)
            env["CARGO_TARGET_DIR"] = str(target_dir)
        run(sys.executable, "tools/pack.py", "youtube-music", cwd=plugins, env=env)
        source = plugins / "dist" / f"youtube-music-{args.version}.noriplugin"
        filename = f"encore-{args.version}.noriplugin"
        package = source.read_bytes()
        with zipfile.ZipFile(source) as archive:
            manifest_bytes = archive.read("plugin.wasm")
            if archive.testzip() is not None or PLUGIN_ID.encode() not in manifest_bytes:
                raise RuntimeError("Built package failed integrity or plugin identity validation")
        (output / filename).write_bytes(package)
        url = f"{args.download_base.rstrip('/')}/{filename}" if args.download_base else filename
        index = {"plugins": [{
            "id": PLUGIN_ID, "name": PLUGIN_NAME, "about": ABOUT,
            "category": "service", "points": ["provider"], "net": HOSTS,
            "versions": [{
                "version": args.version, "api": 8,
                "released": datetime.date.today().isoformat(),
                "url": url, "sha256": hashlib.sha256(package).hexdigest(),
            }],
        }]}
        (output / "index.json").write_text(json.dumps(index, indent=2) + "\n")
        print(output / filename)


if __name__ == "__main__":
    main()
