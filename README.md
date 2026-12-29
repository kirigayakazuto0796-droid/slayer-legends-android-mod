# Slayer Legend offline profile tools

This repository contains static-analysis scripts and a standalone offline JSON profile app. It is not a game-compatible server or a modified game APK.

## Offline profile tool

Open `offline-app/index.html` directly in a browser, or build/install the native Android wrapper under `android-app/`. Both versions need no server, login, or internet connection at runtime. Profiles and snapshots are local to the device. Use **Export JSON file** for a separate backup.

The Android wrapper bundles the HTML app, has no `INTERNET` permission, and uses Android's local file picker for import/export. A verified debug APK is committed at [`dist/offline-profile.apk`](dist/offline-profile.apk). It can be downloaded on Android and installed by allowing the download source in Android settings.

You can also build it locally with `gradle -p android-app assembleDebug`, or run the **Build offline profile APK** workflow in GitHub Actions and download its `offline-profile-debug-apk` artifact.

The HTML version can also be copied onto Android and opened directly. Its local-storage persistence depends on browser handling of local files; the native APK uses app-local WebView storage instead.

## Tests

```sh
python3 -m unittest discover -s offline-app -p "test_*.py" -v
```

## Game compatibility boundary

The profile tool stores caller-provided JSON only. It does not read or write the game's save format, authenticate to the game, implement its server protocol, or make Slayer Legend itself work offline. The IL2CPP dump is partial and the official wire protocol is unknown. The analysis workflow may need internet to download its APK and tools, but that workflow is separate from the standalone offline app.
