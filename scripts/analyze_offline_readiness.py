#!/usr/bin/env python3
"""Find focused network and local-profile symbols for an offline-readiness review."""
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
    r"UnityWebRequest|HttpClient|WebRequest|WebSocket|Socket|"
    r"Firebase|SignInGuest|SignInGoogle|SetToken|"
    r"APIValidator|NetworkCheck|RealtimeNetwork|"
    r"\b(login|authentication|auth|session|heartbeat|timeout|retry)\b", re.I
)
persistence = re.compile(
    r"LoadUserInfo|UserInfoLoad|UserInfo|DatabaseManager|"
    r"LoadGold|OnLoadFromServer|GoldLedgerValidator|"
    r"SaveData|LoadData|SaveUser|LoadUser|"
    r"PlayerPrefs|persistentDataPath|localStorage|"
    r"Serialize|Deserialize|Snapshot|Profile|"
    r"Save\w*\(|Load\w*\(", re.I
)

lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
records, current, namespace = [], None, ""
def finish(rec):
    if rec is None:
        return
    net = [x for x in rec["members"] if network.search(x)]
    local = [x for x in rec["members"] if persistence.search(x)]
    if net or local:
        rec["network"] = net
        rec["persistence"] = local
        records.append(rec)

for line in lines:
    ns = re.match(r"^\s*// Namespace:\s*(.*)", line)
    if ns:
        namespace = ns.group(1).strip()
    m = decl.match(line)
    if m:
        finish(current)
        current = {"name": m.group(1), "namespace": namespace,
                   "header": line.strip(), "members": []}
        continue
    if current and (network.search(line) or persistence.search(line)):
        current["members"].append(line.strip())
finish(current)

with out.open("w", encoding="utf-8") as f:
    f.write("# Offline readiness audit\n\n")
    f.write(
        "Focused static symbol inventory only. This does not prove runtime call order "
        "or that server-dependent features can operate offline. Do not disable "
        "authentication, purchase checks, anti-cheat, or server-authoritative validation.\n\n"
    )
    f.write(f"- Relevant classes: **{len(records)}**\n")
    f.write(f"- Classes with network/auth clues: **{sum(bool(r['network']) for r in records)}**\n")
    f.write(f"- Classes with profile/persistence clues: **{sum(bool(r['persistence']) for r in records)}**\n")
    f.write("- Generic Awake/Start methods are intentionally excluded because they match thousands of unrelated Unity classes.\n")
    f.write("- Offline support requires runtime confirmation with networking unavailable and a valid local save.\n\n")
    for rec in records:
        f.write(f"## {rec['namespace']}.{rec['name']}\n\n{rec['header']}\n\n")
        if rec["network"]:
            f.write("**Network/auth clues**\n")
            for x in rec["network"][:40]:
                f.write(f"- {x[:400]}\n")
            f.write("\n")
        if rec["persistence"]:
            f.write("**Profile/persistence clues**\n")
            for x in rec["persistence"][:40]:
                f.write(f"- {x[:400]}\n")
            f.write("\n")
print(f"Wrote {out}; relevant classes: {len(records)}")
