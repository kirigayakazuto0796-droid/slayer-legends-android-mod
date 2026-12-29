# Offline profile app

Open `index.html` directly in a browser. The browser version does not need a server, internet, account, login, or third-party packages.

The app stores profile JSON and snapshots in the browser's local storage on the current device. It supports loading, editing, saving, snapshot/restore, delete, and JSON import/export. Keep an export backup if the browser may clear site data. Browser support for persistent storage opened from a local file can vary; test the target browser before relying on it.

## Installable Android app

The native wrapper in `android-app/` bundles this UI, stores data in the app's local WebView storage, and declares no internet permission. Build it with:

```sh
gradle -p android-app assembleDebug
```

Or run the **Build offline profile APK** GitHub Actions workflow and download its `offline-profile-debug-apk` artifact. The debug APK is suitable for testing and is signed with the default debug key.

The Android build needs internet to download Gradle/Android build dependencies the first time. The installed app itself makes no internet requests and works offline.

A verified build is included as `dist/offline-profile.apk` in the repository root. On Android, download or copy that APK to the phone, tap it, and allow installation from its source app if prompted.

## Tests

Run the static app checks from the repository root:

```sh
python3 -m unittest discover -s offline-app -p "test_*.py" -v
```

This tool stores generic JSON only. It does not read the game's save format or make Slayer Legend itself work offline.
