#!/usr/bin/env python3
"""Map network dependencies and startup/persistence clues for an offline-readiness review."""
import re
from pathlib import Path

root = Path("output/il2cpp-dump")
src = root / "dump.cs"
out = root / "OFFLINE-READINESS.md"
if not src.is_file():
    out.write_text("# Offline readiness audit\n\nNo IL2CPP dump.cs available.\n", encoding="utf-8")
    raise SystemExit(0)

decl = re.compile(
    r"^\s*(?:(?:public|private|internal|protected)\s+)?"
    r"(?:(?:abstract|sealed|static|partial|new)\s+)*"
    r"(?:class|struct|interface)\s+([A-Za-z_][\w.$<>]*)"
)
network = re.compile(
    r"network|internet|connectivity|reachability|unitywebrequest|httpclient|"
    r"webrequest|websocket|socket|api(client)?|login|auth|session|request|"
    r"response|server|sync|timeout|retry|heartbeat|www\b|grpc|rest", re.I
)
startup = re.compile(
    r"awake|start|initialize|init|bootstrap|loaduser|loadgame|loadsave|"
    r"restore|deserialize|playerdata|userdata|database|save|persist|offline|"
    r"userinfo|profile|localstorage|persistentdata", re.I
)
lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
records, current, namespace = [], None, ""
for line in lines:
    ns = re.match(r"^\s*// Namespace:\s*(.*)", line)
    if ns:
        namespace = ns.group(1).strip()
    m = decl.match(line)
    if m:
        if current:
            records.append(current)
        current = {"name": m.group(1), "namespace": namespace,
                   "header": line.strip(), "members": []}
        continue
    if current and (network.search(line) or startup.search(line)):
        current["members"].append(line.strip())
if current:
    records.append(current)

with out.open("w", encoding="utf-8") as f:
    f.write("# Offline readiness audit\n\n")
    f.write(
        "Static symbol inventory only. This does not prove runtime call order "
        "or that a server-dependent feature can operate offline. Do not "
        "disable authentication, purchase checks, anti-cheat, or "
        "server-authoritative validation.\n\n"
    )
    f.write(f"- Candidate classes: **{len(records)}**\n")
    f.write("- Network clues include HTTP/UnityWebRequest/socket/API/login/session/request/response/server/sync terms.\n")
    f.write("- Startup and persistence clues include initialization, user-data loading, save/restore, profile, and database terms.\n")
    f.write("- Offline support requires runtime confirmation with networking unavailable and a valid local save.\n\n")
    for rec in records:
        net = [x for x in rec["members"] if network.search(x)]
        boot = [x for x in rec["members"] if startup.search(x)]
        f.write(f"## {rec['namespace']}.{rec['name']}\n\n")
        f.write(f"{rec['header']}\n\n")
        if net:
            f.write("**Network/API clues**\n")
            for x in net[:60]:
                f.write(f"- {x[:400]}\n")
            f.write("\n")
        if boot:
            f.write("**Startup/local-data clues**\n")
            for x in boot[:60]:
                f.write(f"- {x[:400]}\n")
            f.write("\n")
print(f"Wrote {out}; candidate classes: {len(records)}")
