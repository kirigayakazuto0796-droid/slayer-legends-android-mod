# Slayer Legend private backend — development scaffold

This is the first local backend foundation, **not yet a compatible replacement for the official game server**. The repository's IL2CPP symbol dump is incomplete and the game's request/response protocol has not yet been established.

## Requirements

- Python 3.10 or newer
- No third-party Python packages

## Run on Windows

From the repository root:

\`\`\`powershell
py -3 private-server/server.py
\`\`\`

The server binds to \`127.0.0.1:8765\` by default and stores local data in \`private-server/data\`. Stop it with Ctrl+C.

## Endpoints

- \`GET /healthz\` — health and compatibility status.
- \`GET /api/v1/profiles/{id}\` — read an opaque local JSON profile.
- \`PUT /api/v1/profiles/{id}\` — store an opaque local JSON profile.
- \`POST /api/v1/profiles/{id}/snapshots\` — create a local JSON snapshot.

Example:

\`\`\`powershell
Invoke-RestMethod http://127.0.0.1:8765/healthz
$body = @{ nickname = "LocalTest"; progress = @{ level = 1 } } | ConvertTo-Json
Invoke-RestMethod -Method Put -Uri http://127.0.0.1:8765/api/v1/profiles/demo -ContentType "application/json" -Body $body
Invoke-RestMethod http://127.0.0.1:8765/api/v1/profiles/demo
\`\`\`

## Run tests

\`\`\`powershell
py -3 -m unittest discover -s private-server -p "test_*.py" -v
\`\`\`

## Important limitations

- The game has **not** been redirected to this backend.
- No official API endpoints, payload formats, authentication, signatures, or protocol have been reverse-engineered yet.
- This service stores caller-supplied JSON as local data; it does not invent game state or implement combat, dungeon rewards, purchases, currencies, account login, or anti-cheat.
- Keep the bind address at loopback. The development scaffold has no authentication and must not be exposed to a LAN or public internet.
- Do not use this to impersonate the official service, bypass purchase checks, or alter server-authoritative balances.

## Next engineering phase

1. Recover a complete managed/native symbol map and inspect network/bootstrap call sites.
2. Observe legitimate client/server traffic from an account and device you control, without extracting secrets or bypassing access controls.
3. Document the minimum protocol needed for local profile loading and saving.
4. Add protocol-compatible handlers only after the formats and semantics are verified.
5. Test with a disposable local profile and preserve the original APK and saves.
