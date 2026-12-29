#!/usr/bin/env python3
"""Index only concrete startup/auth/profile method signatures from dump.cs."""
import re
from pathlib import Path

root = Path("output/il2cpp-dump")
src = root / "dump.cs"
out = root / "OFFLINE-READINESS.md"
if not src.is_file():
    out.write_text("# Offline readiness audit\n\nNo IL2CPP dump.cs available.\n", encoding="utf-8")
    raise SystemExit(0)

targets = {
    "authentication": re.compile(r"\b(SignInGuest|SignInGoogle|SetToken|SetTokenAsync)\s*\("),
    "network": re.compile(r"\b(NetworkCheck|GetIpAddress|RequestCoutryCode|RequestCoutryCodeByIP)\s*\("),
    "profile_load": re.compile(r"\b(LoadUserInfo|LoadGold|LoadBeast|OnLoadFromServer)\s*\("),
    "persistence": re.compile(r"\b(SaveAllData_Button|Button_SaveAlldata|SaveGuard|AutoSaveModeInit|SavePossible)\b"),
    "server_validation": re.compile(r"\b(CheckValue|CheckRewardResult|PostLog|ValidateNow|ReportGoldInvariant)\s*\("),
}
decl = re.compile(
    r"^\s*(?:(?:public|private|internal|protected)\s+)?"
    r"(?:(?:abstract|sealed|static|partial|new)\s+)*"
    r"(?:class|struct|interface)\s+([A-Za-z_][\w.$<>]*)"
)
lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
records, current, namespace = [], None, ""
def finish(rec):
    if rec and any(rec["matches"].values()):
        records.append(rec)

for line in lines:
    ns = re.match(r"^\s*// Namespace:\s*(.*)", line)
    if ns:
        namespace = ns.group(1).strip()
    m = decl.match(line)
    if m:
        finish(current)
        current = {"name": m.group(1), "namespace": namespace,
                   "header": line.strip(), "matches": {k: [] for k in targets}}
        continue
    if current:
        for category, pattern in targets.items():
            if pattern.search(line) and ("(" in line or category == "persistence"):
                current["matches"][category].append(line.strip())
finish(current)

counts = {k: sum(bool(r["matches"][k]) for r in records) for k in targets}
with out.open("w", encoding="utf-8") as f:
    f.write("# Offline readiness audit\n\n")
    f.write("Focused static method-signature index. This is not method-body analysis and does not establish runtime call order or offline compatibility.\n\n")
    f.write(f"- Classes with exact target signatures: **{len(records)}**\n")
    for category, count in counts.items():
        f.write(f"- Classes with {category.replace('_', ' ')} evidence: **{count}**\n")
    f.write("\nGeneric Unity lifecycle methods, arbitrary serialized fields, and generic Load/Save names are excluded.\n")
    f.write("Authentication, purchase checks, anti-cheat, and server-authoritative currency/reward validation must not be bypassed.\n\n")
    for rec in records:
        f.write(f"## {rec['namespace']}.{rec['name']}\n\n{rec['header']}\n\n")
        for category, matches in rec["matches"].items():
            if matches:
                f.write(f"**{category.replace('_', ' ').title()} signatures**\n")
                for item in matches[:30]:
                    f.write(f"- {item[:400]}\n")
                f.write("\n")
print(f"Wrote {out}; classes with exact target signatures: {len(records)}")
