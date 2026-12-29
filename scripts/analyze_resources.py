#!/usr/bin/env python3
"""Inventory currency/item persistence and server-facing symbols from IL2CPP dump."""
import re
from pathlib import Path

root = Path("output/il2cpp-dump")
root.mkdir(parents=True, exist_ok=True)
src = root / "dump.cs"
out = root / "RESOURCE-AUDIT.md"
if not src.is_file():
    out.write_text("# Resource persistence audit\n\nNo dump.cs available.\n", encoding="utf-8")
    raise SystemExit(0)

class_re = re.compile(r"^(?:(?:public|private|internal|protected)\s+)?(?:(?:abstract|sealed|static|partial)\s+)*(?:class|struct|enum|interface)\s+([A-Za-z_][\w.]*)")
rva_re = re.compile(r"// RVA:\s*(0x[0-9A-Fa-f]+).*?—\s*`?(.*?)`?\s*$")
resource_terms = re.compile(r"currency|diamond|gold|coin|gem|ticket|item|inventory|material|wallet|resource|reward|purchase|shop|playerdata|userdata|save|load|secure", re.I)
persist_terms = re.compile(r"save|load|serialize|deserialize|playerprefs|secure|local|cache|file|database", re.I)
server_terms = re.compile(r"request|response|validate|purchase|buy|reward|claim|server|api|sync", re.I)

lines = src.read_text(encoding="utf-8", errors="replace").splitlines()
records = []
namespace = ""
current = None
for line in lines:
    ns = re.match(r"^// Namespace:\s*(.*)", line)
    if ns:
        namespace = ns.group(1).strip()
    cm = class_re.match(line)
    if cm:
        if current:
            records.append(current)
        current = {"name": cm.group(1), "namespace": namespace, "header": line.strip(), "kind": ("enum" if re.search(r"\benum\b", line) else "type"), "members": []}
        continue
    if current and (current["kind"] == "enum" or resource_terms.search(line) or rva_re.search(line)):
        current["members"].append(line.strip())
if current:
    records.append(current)

selected = []
for rec in records:
    class_hit = bool(resource_terms.search(rec["name"]))
    relevant = [x for x in rec["members"] if resource_terms.search(x)]
    if class_hit or relevant:
        persist = [x for x in relevant if persist_terms.search(x)]
        server = [x for x in relevant if server_terms.search(x)]
        selected.append((rec, relevant[:80], persist[:30], server[:30]))

with out.open("w", encoding="utf-8") as f:
    f.write("# Resource persistence and authority audit\n\n")
    f.write("Static symbol inventory from the partial IL2CPP dump. A method name is a lead, not proof of its runtime behavior. This report does not modify game data or bypass server validation, purchases, or account controls.\n\n")
    f.write(f"- Candidate types: **{len(selected)}**\n")
    f.write("- Persistence clues are names containing save/load/serialization/local/cache/secure terms.\n")
    f.write("- Server-facing clues are names containing request/response/validate/purchase/reward/sync terms.\n")
    f.write("- Neither category proves where an individual balance is authoritatively stored. Runtime traces or official offline-mode testing are required.\n\n")
    for rec, relevant, persist, server in selected:
        f.write(f"## {rec['namespace']}.{rec['name']}\n\n")
        f.write(f"`{rec['header']}`\n\n")
        if rec["kind"] == "enum":
            values = [x for x in relevant if re.search(r"=\s*-?\d+", x)]
            if values:
                f.write("**Enum values (resource identifiers)**\n")
                for x in values:
                    f.write(f"- `{x[:300]}`\n")
                f.write("\n")
        if persist:
            f.write("**Persistence-related symbol clues**\n")
            for x in persist:
                f.write(f"- `{x[:500]}`\n")
            f.write("\n")
        if server:
            f.write("**Server/request/validation-related symbol clues**\n")
            for x in server:
                f.write(f"- `{x[:500]}`\n")
            f.write("\n")
        if not persist and not server:
            f.write("**Relevant members**\n")
            for x in relevant[:40]:
                f.write(f"- `{x[:500]}`\n")
            f.write("\n")
print(f"Wrote {out}; selected {len(selected)} candidate types")
