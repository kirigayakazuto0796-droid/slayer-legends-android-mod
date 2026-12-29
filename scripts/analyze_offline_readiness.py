#!/usr/bin/env python3
"""Build a narrow index of game startup, auth, profile and save symbols."""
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
    r"FirebaseAuth|FirebaseUser|FirebaseApp|SignInGuest|SignInGoogle|SetToken|"
    r"APIValidator|NetworkCheck|RealtimeNetwork|Disconnected_RealtimeNetwork|"
    r"CheckRewardResult|CheckValue\(|PostLog\(|"
    r"\b(login|authentication|heartbeat|retry)\b", re.I
)
profile = re.compile(
    r"DatabaseManager|\bUserInfo\b|UserInfoLoad|LoadUserInfo|"
    r"IsUserInfoLoaded|SaveAllData|SavePossible|SaveGuard|AutoSave|"
    r"PlayerPrefs|persistentDataPath|File\.Write|File\.Read|"
    r"JsonUtility|SerializeTo|Deserialize|"
    r"GoldLedgerValidator|OnLoadFromServer|DropAmountValidator|"
    r"CurrencyData|LoadGold\(", re.I
)

lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
records, current, namespace = [], None, ""
def finish(rec):
    if rec is None:
        return
    net = [x for x in rec["members"] if network.search(x)]
    data = [x for x in rec["members"] if profile.search(x)]
    if net or data:
        rec["network"] = net
        rec["profile"] = data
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
    if current and (network.search(line) or profile.search(line)):
        current["members"].append(line.strip())
finish(current)

with out.open("w", encoding="utf-8") as f:
    f.write("# Offline readiness audit\n\n")
    f.write(
        "Narrow static symbol index for authentication/network and profile/save paths. "
        "Signatures are not method-body evidence and do not prove runtime call order. "
        "Do not disable authentication, purchase checks, anti-cheat, or server-authoritative validation.\n\n"
    )
    f.write(f"- Relevant classes: **{len(records)}**\n")
    f.write(f"- Classes with auth/network symbols: **{sum(bool(r['network']) for r in records)}**\n")
    f.write(f"- Classes with profile/save symbols: **{sum(bool(r['profile']) for r in records)}**\n")
    f.write("- Generic Unity lifecycle methods, serialized fields, and generic Load/Save names are excluded.\n")
    f.write("- Runtime confirmation still requires a backed-up legitimate profile and non-sensitive device logs.\n\n")
    for rec in records:
        f.write(f"## {rec['namespace']}.{rec['name']}\n\n{rec['header']}\n\n")
        if rec["network"]:
            f.write("**Network/auth symbols**\n")
            for x in rec["network"][:50]:
                f.write(f"- {x[:400]}\n")
            f.write("\n")
        if rec["profile"]:
            f.write("**Profile/save symbols**\n")
            for x in rec["profile"][:50]:
                f.write(f"- {x[:400]}\n")
            f.write("\n")
print(f"Wrote {out}; relevant classes: {len(records)}")
