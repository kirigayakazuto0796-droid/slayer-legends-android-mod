# Game offline compatibility boundary

The standalone profile app now lives in `offline-app/` with an installable Android wrapper in `android-app/`. These tools are local-only; they do not contact the game backend.

## What is verified

- The profile editor is a self-contained HTML page with profile editing, snapshots, and JSON import/export.
- The Android wrapper stores profile data in app-private preferences and bundles the page locally.
- The wrapper declares no internet permission and blocks WebView network loads.
- Game compatibility remains unverified. The available IL2CPP dump is partial and the official game protocol is unknown.

## What is not provided

- Offline authentication or login for Slayer Legend.
- A replacement for the official game backend or support for the game's save format.
- Changes to game authentication, TLS, purchases, anti-cheat, or server-authoritative rewards and currency.

The debug APK build requires Android SDK and Gradle dependencies. After installation, the app itself is designed to work without internet. Test the APK on a disposable device profile and export backups as needed.
