# Encore by Kiyoko

Encore is a community YouTube Music provider for Nori. It tries **Opus 774**, then **AAC/M4A 141**, then the best standard audio stream it can resolve. Premium availability depends on your account and the track.

## Install a local build

In Nori 1.3.3 on Android, open **Settings → Plugins → Get plugins → Install from file**. Choose the built `.noriplugin`. Then add an **Encore by Kiyoko** profile and sign in with your own account. The new plugin ID creates a separate profile from the earlier prototype.

## Build

Install Git, Python 3.11 or newer, Node.js, Rust 1.97.1 with the `wasm32-wasip2` target, and WASI SDK 34. Run the following from the root of this repository.

```sh
python3 tools/build.py --wasi-sdk /path/to/wasi-sdk-34
```

The builder checks out pinned upstream source, applies the patches, and prepares the public YouTube player JavaScript on your machine. It writes `dist/encore-0.1.0.noriplugin` and `dist/index.json`. Repeat `--include PLAYER_ID` to prepare additional player versions observed during a rollout. Pass `--version` for a new package version. Pass `--download-base` with the HTTPS directory serving the package if you host the index separately.

## Compatibility

The underlying resolver was verified on Nori 1.3.3 on Android with Premium Opus 774, AAC 141, and standard Opus 251. Android also passed tests for forward and backward seeking and recovery from HTTP 403 on first open. These checks were on the prototype before the public rename.

## Credits

Maintained by Kiyoko. The provider derives from [Nori’s YouTube Music plugin](https://github.com/norifm/nori-plugins/tree/main/youtube-music) and uses [innertube-music](https://github.com/filipton/innertube-music), [yt-dlp EJS](https://github.com/yt-dlp/ejs), and [QuickJS-NG](https://github.com/quickjs-ng/quickjs). See [LICENSE](LICENSE) and [third-party notices](licenses/README.md).
