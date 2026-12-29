# Slayer Legend private backend — development scaffold

This is a local JSON profile-store foundation, **not a compatible replacement for the official game server**. The IL2CPP symbol dump is incomplete and the game's request/response protocol has not been established.

## Requirements

- Python 3.10 or newer
- No third-party Python packages

## Run on Windows

From the repository root:

\`\`\`powershell
py -3 private-server/server.py
\`\`\`

The server binds to \`127.0.0.1:8765\` by default and stores local data in \`private-server/data\`. Stop it with Ctrl+C.

## Local development endpoints

- \`GET /healthz\` — health and compatibility status.
- \`GET /api/v1/profiles/{id}\` — read a local JSON profile; legacy plain-object files are migrated to schema version 1 on read.
- \`PUT /api/v1/profiles/{id}\` — store an opaque local JSON profile.
- \`POST /api/v1/profiles/{id}/snapshots\` — create a snapshot of the current profile. Send a JSON confirmation object, e.g. \`{"confirm":true}\`.
- \`GET /api/v1/profiles/{id}/snapshots\` — list snapshot filenames.
- \`POST /api/v1/profiles/{id}/restore/{snapshot-filename}\` — restore a listed snapshot. Send a JSON confirmation object.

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
- This service stores caller-supplied JSON as local data; it does not implement combat, dungeon rewards, purchases, currencies, account login, or anti-cheat.
- Keep the bind address at loopback. The development scaffold has no authentication and must not be exposed to a LAN or public internet.
- Do not use this to impersonate the official service, bypass purchase checks, or alter server-authoritative balances.

## Next engineering phase

1. Recover a complete, authorized symbol map and inspect network/bootstrap call sites.
2. Use a vendor-provided test/sandbox API or documented protocol, if available.
3. Document the minimum supported profile format and save semantics.
4. Add protocol-compatible handlers only after formats and semantics are verified.
5. Test with disposable local profiles and preserve original saves.
