#!/usr/bin/env python3
"""Extract bounded ARM64 BLR call-site context without guessing indirect targets."""
import re
from pathlib import Path

src = Path("output/il2cpp-dump/NATIVE-DISASSEMBLY.md")
out = Path("output/il2cpp-dump/INDIRECT-CALLS.md")
out.parent.mkdir(parents=True, exist_ok=True)
if not src.is_file():
    out.write_text("# Indirect call sites\n\nNo native disassembly available.\n", encoding="utf-8")
    raise SystemExit(0)

sections = re.split(r"(?m)^## ", src.read_text(encoding="utf-8", errors="replace"))[1:]
interesting = re.compile(r"PlayerBase\.(?:GetDmg|CalculateSkillDmg)|EnemyBase\.(?:GetDmg|NormalMonsterDmg_Cal|BossMonsterDmg_Cal|SpecialBossDmg_Cal)")
rows = []
for sec in sections:
    lines = sec.splitlines()
    name = lines[0].strip()
    if not interesting.search(name):
        continue
    for i, line in enumerate(lines):
        m = re.match(r"^([0-9A-Fa-f]{16}):\s+blr\s+(x\d+)", line)
        if not m:
            continue
        addr, reg = int(m.group(1), 16), m.group(2)
        window = lines[max(0, i-6):min(len(lines), i+3)]
        joined = " ".join(window)
        offsets = sorted(set(re.findall(r"\[(?:x\d+),\s*#(0x[0-9A-Fa-f]+)\]", joined)))
        if re.search(r"\[x\d+\].*\n.*\[x\d+,\s*#0x", "\n".join(window)):
            pattern = "object/vtable load pattern possible"
        elif re.search(r"ldr\s+x\d+,\s*\[x\d+,\s*#0x", joined):
            pattern = "indirect function-pointer load; source unresolved"
        else:
            pattern = "indirect call; source unresolved"
        rows.append((name, addr, reg, offsets, pattern, window))

with out.open("w", encoding="utf-8") as f:
    f.write("# Indirect ARM64 call-site clues\n\n")
    f.write("This is a context extractor, not a devirtualizer. BLR targets are runtime register values; offsets below are load offsets observed near each call and are not asserted to be vtable slot numbers or method IDs.\n\n")
    f.write(f"Call sites extracted: **{len(rows)}**\n\n")
    for name, addr, reg, offsets, pattern, window in rows:
        f.write(f"## {name} — 0x{addr:X}\n\n")
        f.write(f"- Call instruction: `blr {reg}`\n- Context classification: {pattern}\n")
        f.write("- Nearby memory offsets: " + (", ".join(offsets) if offsets else "none parsed") + "\n\n")
        f.write("```asm\n" + "\n".join(window) + "\n```\n\n")
print(f"Wrote {out}; extracted {len(rows)} indirect call sites")
