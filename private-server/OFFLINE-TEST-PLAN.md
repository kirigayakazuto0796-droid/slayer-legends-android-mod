# Offline/private-backend development plan

## Current verified state

- GitHub Actions successfully runs static analysis and the Python private-backend unit tests.
- The private backend is a generic local JSON profile store bound to 127.0.0.1 by default. It is not compatible with the game's protocol yet.
- The available IL2CPP dump is partial: dump.cs exists, but Il2CppDumper did not produce a complete Assembly-CSharp.dll or full method bodies.
- Static signatures identify Firebase guest/Google sign-in and token setup, DatabaseManager network checks and save entry points, user-info/currency loading, and server-side currency/reward validation entry points.
- Static signatures do not establish which calls execute during startup, whether local data is sufficient to enter gameplay, or what the official wire protocol looks like.

## Work that can be completed without a phone

1. Keep the static audit narrow and signature-based; avoid interpreting broad keyword matches as proof.
2. Test the local backend independently: health check, profile create/read/update, invalid IDs, malformed JSON, oversized request bodies, and snapshot creation.
3. Add schema/version metadata and backup/restore for the backend's own local JSON profiles.
4. Document the distinction between local development profile data and the game's actual save format.
5. Preserve a protocol gap list. Do not invent endpoint names, payloads, credentials, signatures, or server responses.

## Work that cannot be honestly verified without a game runtime

- Actual startup sequence and whether sign-in is mandatory.
- Whether the app loads an existing local profile with networking unavailable.
- Exact game request/response serialization and production service contract.
- Whether the game accepts any replacement backend.

## Safety and data integrity boundaries

Do not bypass account authentication, TLS protections, purchase verification, anti-cheat, or server-authoritative reward/currency validation. Do not alter real account balances or fabricate purchase/reward results. Use only disposable local test profiles and keep the server loopback-only until it has appropriate authentication and hardening.

## Next milestone

Complete and test the local profile-store foundation and produce a precise static symbol report. Mark game compatibility as unverified until a legitimate runtime test or an official test protocol is available.
