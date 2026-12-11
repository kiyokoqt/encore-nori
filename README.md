# Encore by Kiyoko

Encore is a community YouTube Music provider for Nori. It tries **Opus 774**, then **AAC/M4A 141**, then the best standard audio stream it can resolve. Premium availability depends on your account and the track.

## Install

In Nori 1.3.3 on Android, go to **Settings → Plugins → Get plugins → Repos** and add `kiyokoqt/encore-nori`. Install **Encore by Kiyoko** from the repository. You can also download the `.noriplugin` from GitHub Releases and choose **Install from file**.

Then go to **Settings → Profiles → Add profile**, select **Encore by Kiyoko**, and sign in with your own account. The new plugin ID creates a separate profile from the earlier prototype.

## Build

Install Git, Python 3.11 or newer, Rust 1.97.1 with the `wasm32-wasip2` target, and WASI SDK 34. Run the following from the root of this repository.

```sh
python3 tools/build.py --wasi-sdk /path/to/wasi-sdk-34
```

The builder checks out pinned upstream source and applies the patches. It writes `dist/encore-0.2.1.noriplugin` and `dist/index.json`. Encore fetches YouTube's active player script at playback time and processes it in Nori's sandbox. The build and package contain no copy of that player script. Pass `--version` for a new package version and `--download-base` for the HTTPS directory serving the package if you host the index separately.

## Compatibility

The underlying resolver was verified on Nori 1.3.3 on Android with Premium Opus 774, AAC 141, and standard Opus 251. Android also passed tests for forward and backward seeking and recovery from HTTP 403 on first open. These checks were on the prototype before the public rename.

## Credits

Maintained by Kiyoko. The provider derives from [Nori’s YouTube Music plugin](https://github.com/norifm/nori-plugins/tree/main/youtube-music) and uses [innertube-music](https://github.com/filipton/innertube-music), [yt-dlp EJS](https://github.com/yt-dlp/ejs), and [QuickJS-NG](https://github.com/quickjs-ng/quickjs). See [LICENSE](LICENSE) and [third-party notices](licenses/README.md).
